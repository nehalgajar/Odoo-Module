# -*- coding: utf-8 -*-
# Part of Aktiv software.
# See LICENSE file for full copyright and licensing details.

import io
import os
import polib
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.modules.module import get_module_path
from odoo.tools.translate import trans_export

_logger = logging.getLogger(__name__)

try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None
    _logger.warning("Python package 'deep_translator' is required." \
        "Install it in your Odoo environment."
        "Auto translation will not work without it."
    )


class TranslationAutoSyncWizard(models.TransientModel):
    _name = 'translation.auto.sync'
    _description = 'Translations Auto Sync'

    @api.model
    def _default_lang_ids(self):
        return self.env['res.lang'].search([
            ('active', '=', True)
        ]).ids

    lang_ids = fields.Many2many(
        'res.lang',
        string='Languages',
        default=_default_lang_ids,
        help='Selected languages for translation generation.',
    )
    module_ids = fields.Many2many(
        'ir.module.module',
        string='Installed Modules',
        domain=[('state', '=', 'installed')],
        help='Only selected modules are processed.',
    )

    def _translate_text(self, translator, text):
        """
        Translate the given text using the provided translator instance.

        :param translator: Translator object used to translate text.
        :param text: Text string to translate.
        :return: Translated text if successful, otherwise an empty string.
        """
        if not text:
            return ''
        try:
            return translator.translate(text)
        except Exception:
            return ''

    def _get_translator(self, lang_code):
        """
        Create and return a GoogleTranslator instance for the given language.

        This method first converts the Odoo language code into a format
        supported by GoogleTranslator. If translator initialization fails,
        it falls back to using the locale-based language code.

        :param lang_code: Odoo language code (e.g. 'fr_FR', 'de_DE').
        :return: Configured GoogleTranslator instance.
        :raises UserError: If the deep_translator package is not installed.
        """
        target_code = self._lang_to_google_code(lang_code)
        try:
            return GoogleTranslator(source='auto', target=target_code)
        except Exception:
            locale_code = (lang_code or '').replace('_', '-')
            return GoogleTranslator(source='auto', target=locale_code)

    def _lang_to_google_code(self, lang_code):
        """
        Convert an Odoo language code into a Google Translator language code.
        :param lang_code: Odoo language code.
        :return: Base language code compatible with GoogleTranslator.
        """
        if not lang_code:
            return 'en'

        return lang_code.split('_', 1)[0].lower()

    def _build_auto_translated_po(self, module_name, lang_code):
        """Build or update a PO file for the given module and language."""
        with io.BytesIO() as buffer:
            exported = trans_export(
                lang_code, [module_name], buffer, 'po', self.env
            )
            if not exported:
                return None, 'skipped'
            base_po = polib.pofile(
                buffer.getvalue().decode('utf-8')
            )
        module_path = get_module_path(module_name)
        if not module_path:
            return None, 'skipped'

        i18n_dir = os.path.join(module_path, 'i18n')
        os.makedirs(i18n_dir, exist_ok=True)
        po_path = os.path.join(i18n_dir, f'{lang_code}.po')
        existed_before = os.path.exists(po_path)

        existing_po = polib.pofile(po_path) if os.path.exists(po_path) else polib.POFile()
        old_content = existing_po.__unicode__() if existed_before else ''

        existing_map = {}
        for old_entry in existing_po:
            if old_entry.obsolete:
                continue
            existing_map[(old_entry.msgid, tuple(old_entry.occurrences))] = old_entry.msgstr

        translator = self._get_translator(lang_code)
        changed = not existed_before
        new_keys = set()

        for entry in base_po:
            key = (entry.msgid, tuple(entry.occurrences))
            new_keys.add(key)
            kept_value = existing_map.get(key)
            if kept_value:
                entry.msgstr = kept_value
                continue

            if entry.msgid and not entry.msgstr:
                translated = self._translate_text(translator, entry.msgid)
                entry.msgstr = translated
                if translated:
                    changed = True

        # Detect removed terms: if key existed in old PO but no longer exists in exported PO.
        removed_keys = set(existing_map.keys()) - new_keys
        if removed_keys:
            changed = True

        new_content = base_po.__unicode__()
        if existed_before and new_content == old_content:
            return po_path, 'skipped'

        if not changed and existed_before:
            return po_path, 'skipped'

        base_po.save(po_path)
        return po_path, ('updated' if existed_before else 'created')

    def action_generate(self):
        """Generate or update PO files for selected modules and languages."""
        self.ensure_one()
        if not self.lang_ids:
            raise UserError(_('Please select at least one language.'))
        if not self.module_ids:
            raise UserError(_('Please select at least one installed module.'))

        generated_files = []
        created_count = 0
        updated_count = 0
        skipped_count = 0
        for module in self.module_ids:
            for lang in self.lang_ids:
                if lang.code == 'en_US':
                    skipped_count += 1
                    continue
                po_path, status = self._build_auto_translated_po(module.name, lang.code)
                if po_path:
                    generated_files.append(po_path)
                if status == 'created':
                    created_count += 1
                elif status == 'updated':
                    updated_count += 1
                else:
                    skipped_count += 1

        # Refresh transifex.code.translation only once, after processing all modules/langs.
        self.env['transifex.code.translation']._load_code_translations(
            module_names=self.module_ids.mapped('name'),
            langs=self.lang_ids.mapped('code'),
        )

        # Upgrade selected modules in database after PO processing is completed.
        # This ensures updated PO files are loaded through normal module upgrade flow.
        modules_to_upgrade = self.module_ids.filtered(lambda m: m.state in ('installed', 'to upgrade'))
        if modules_to_upgrade:
            modules_to_upgrade.button_immediate_upgrade()

        message = _(
            'PO processing done. Created: %(c)s, Updated: %(u)s, Skipped (no changes): %(s)s.'
        ) % {'c': created_count, 'u': updated_count, 's': skipped_count}
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Translation Sync Done'),
                'message': message,
                'type': 'success',
                'sticky': False,
            }
        }
