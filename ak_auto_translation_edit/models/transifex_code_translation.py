# -*- coding: utf-8 -*-
# Part of Aktiv software.
# See LICENSE file for full copyright and licensing details.

import os

from odoo import _, api, models
from odoo.exceptions import UserError
from odoo.modules.module import get_module_path
from odoo.tools.translate import CodeTranslations, get_po_paths, translation_file_reader


class TransifexCodeTranslation(models.Model):
    _inherit = 'transifex.code.translation'

    @api.model
    def google_translate_batch(self, source_text, lang_codes):
        """Used by EN translation popup to auto-fill target languages."""
        if not source_text:
            return {}
        if not lang_codes:
            return {}
        try:
            from deep_translator import GoogleTranslator
        except Exception as err:
            raise UserError(_(
                "Python package 'deep_translator' is required. Error: %s"
            ) % err)

        results = {}
        for lang_code in lang_codes:
            base_code = (lang_code or '').split('_', 1)[0].lower()
            try:
                translator = GoogleTranslator(source='auto', target=base_code)
            except Exception:
                locale_code = (lang_code or '').replace('_', '-')
                translator = GoogleTranslator(source='auto', target=locale_code)
            try:
                results[lang_code] = translator.translate(source_text) or source_text
            except Exception:
                results[lang_code] = source_text
        return results

    def _skip_side_effects(self):        
        return bool(self.env.context.get('skip_translation_side_effects'))

    def _load_code_translations(self, module_names=None, langs=None):
        """Load translations from files but preserve manual DB edits."""
        res = super()._load_code_translations(module_names, langs)
        if module_names is None:
            module_names = self.env['ir.module.module'].search([
                ('state', '=', 'installed')
            ]).mapped('name')

        if langs is None:
            langs = [lang for lang, _ in self._get_languages() if lang != 'en_US']
        self.env.cr.execute(f'SELECT source, module, lang FROM {self._table}')
        existing = set(self.env.cr.fetchall())
        self.env.cr.execute(
            f"""
                SELECT DISTINCT module, lang
                FROM {self._table}
                WHERE module = ANY(%s) AND lang = ANY(%s)
            """,
            [list(module_names), list(langs)],
        )
        loaded_pairs = set(self.env.cr.fetchall())
        create_vals = []

        for module_name in module_names:
            module_path = get_module_path(module_name)
            if not module_path:
                continue
            i18n_path = os.path.join(module_path, 'i18n')
            if not os.path.isdir(i18n_path):
                continue
            for lang in langs:
                # Major performance optimization:
                # if module/lang is already loaded, skip expensive PO parsing.
                if (module_name, lang) in loaded_pairs:
                    continue
                for po_path in get_po_paths(module_name, lang):
                    try:
                        with open(po_path, 'rb') as fileobj:
                            for entry in translation_file_reader(fileobj, fileformat='po'):
                                src = entry.get('src')
                                if not src:
                                    continue
                                key = (src, module_name, lang)
                                if key in existing:
                                    continue
                                create_vals.append({
                                    'source': src,
                                    'value': entry.get('value') or '',
                                    'module': module_name,
                                    'lang': lang,
                                })
                                existing.add(key)
                    except Exception:
                        continue
                loaded_pairs.add((module_name, lang))
        if create_vals:
            self.sudo().with_context(skip_translation_side_effects=True).create(create_vals)
        return res

    @api.model
    def _patch_code_translation(self):
        """Patch `CodeTranslations` to load translations from DB instead of files."""
        if getattr(CodeTranslations, '_patched_custom', False):
            return

        def load_db_cache(env):
            env.cr.execute("""
                SELECT DISTINCT ON (module, lang, source) module, lang, source, value
                FROM transifex_code_translation
                ORDER BY module, lang, source, id DESC
            """)
            data = env.cr.fetchall()
            cache = {}
            for module, lang, src, val in data:
                cache.setdefault((module, lang), {})[src] = val
            return cache

        db_cache = load_db_cache(self.env)
        original_method = CodeTranslations._get_code_translations

        def custom_method(module_name, lang, filter_func):
            translations = original_method(module_name, lang, filter_func)
            override = db_cache.get((module_name, lang), {})
            if override:
                translations.update(override)
            return translations

        CodeTranslations._get_code_translations = custom_method
        CodeTranslations._patched_custom = True

    def _clear_runtime_translation_cache(self):
        """Clear runtime caches to ensure translation updates take effect immediately."""
        from odoo.tools.translate import code_translations

        for record in self:
            cache_key = (record.module, record.lang)
            code_translations.python_translations.pop(cache_key, None)
            code_translations.web_translations.pop(cache_key, None)

    def _apply_value_to_ui(self):
        """Apply edited `value` to translated UI fields using PO occurrences."""
        self.ensure_one()
        for po_path in get_po_paths(self.module, self.lang):
            try:
                with open(po_path, 'rb') as fileobj:
                    entries = list(translation_file_reader(fileobj, fileformat='po'))
            except Exception:
                continue

            matching = [e for e in entries if e.get('src') == self.source]
            for entry in matching:
                entry_type = entry.get('type')
                if entry_type not in ('model', 'model_terms'):
                    continue

                name = entry.get('name') or ''
                if ',' not in name:
                    continue
                field_name = name.split(',', 1)[1]

                module = entry.get('module') or self.module
                xml_name = entry.get('imd_name')
                model_name = entry.get('imd_model')
                if not module or not xml_name or not model_name:
                    continue

                target = self.env['ir.model.data']._xmlid_to_res_model_res_id(
                    f'{module}.{xml_name}', raise_if_not_found=False
                )
                if not target:
                    continue

                target_model, res_id = target
                if target_model != model_name:
                    continue

                record = self.env[target_model].browse(res_id).exists()
                if not record or field_name not in record._fields:
                    continue

                try:
                    if entry_type == 'model':
                        record.update_field_translations(field_name, {self.lang: self.value})
                    else:
                        record.update_field_translations(field_name, {self.lang: {self.source: self.value}})
                except Exception:
                    # keep editing resilient: don't block write on one bad target
                    continue

    def write(self, vals):
        """
        Update translation records and synchronize related UI translations.
        :param vals: Dictionary of values to update.
        :return: Result of the parent write operation.
        """
        res = super().write(vals)
        if self._skip_side_effects():
            return res
        if 'value' in vals:
            # Normalize duplicates so same (module, lang, source) always has one effective value.
            for record in self:
                self.env.cr.execute(
                    f"""
                        UPDATE {self._table}
                           SET value = %s
                         WHERE module = %s
                           AND lang = %s
                           AND source = %s
                    """,
                    [record.value, record.module, record.lang, record.source],
                )
            for record in self:
                record._apply_value_to_ui()

            self._clear_runtime_translation_cache()
            self.env.registry.clear_cache()
            CodeTranslations._patched_custom = False
            self._patch_code_translation()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        """
        Create translation records and apply related UI translations.

        After record creation, this method:
        - Skips additional processing when side effects are disabled.
        - Applies translation values to related UI elements.
        - Clears runtime translation caches to reflect updates immediately.

        :param vals_list: List of dictionaries containing record values.
        :return: Created translation records.
        """
        records = super().create(vals_list)
        if self._skip_side_effects():
            return records
        for record in records:
            if record.value:
                record._apply_value_to_ui()
        records._clear_runtime_translation_cache()
        return records

    @api.model
    def reload(self):
        """Reload from files but preserve manual DB edits."""
        backup_rows = self.sudo().search([]).read(['source', 'module', 'lang', 'value'])
        backup_map = {(r['source'], r['module'], r['lang']): r['value'] for r in backup_rows}

        res = super(
            TransifexCodeTranslation,
            self.with_context(skip_translation_side_effects=True)
        ).reload()

        current = self.sudo().search([])
        current_map = {(r.source, r.module, r.lang): r for r in current}

        to_create = []
        for key, value in backup_map.items():
            rec = current_map.get(key)
            if rec:
                if rec.value != value:
                    rec.with_context(skip_translation_side_effects=True).write({'value': value})
            else:
                src, module, lang = key
                to_create.append({
                    'source': src,
                    'module': module,
                    'lang': lang,
                    'value': value,
                })

        if to_create:
            self.sudo().with_context(skip_translation_side_effects=True).create(to_create)

        # Refresh runtime cache once at the end.
        self._clear_runtime_translation_cache()
        self.env.registry.clear_cache()
        CodeTranslations._patched_custom = False
        self._patch_code_translation()

        return res

    def init(self):
        """Ensure code translations are loaded and patched at module initialization."""
        self._patch_code_translation()
