/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { TranslationDialog } from "@web/views/fields/translation_dialog";

patch(TranslationDialog.prototype, {
    async onAutoTranslate() {
        if (!this.terms.length) {
            return;
        }

        // Prefer English source term, fallback to current first source/value.
        const enTerm = this.terms.find((t) => t.lang === "en_US");
        const sourceText =
            (enTerm && (this.updatedTerms[enTerm.id] ?? enTerm.value ?? enTerm.source)) ||
            this.terms[0].source ||
            this.terms[0].value;

        if (!sourceText) {
            return;
        }

        const targetLangs = this.terms
            .map((t) => t.lang)
            .filter((lang) => lang && lang !== "en_US");

        const translatedMap = await this.orm.call(
            "transifex.code.translation",
            "google_translate_batch",
            [sourceText, targetLangs]
        );

        const translations = {};
        let translatedCount = 0;
        for (const term of this.terms) {
            if (term.lang === "en_US") {
                continue;
            }
            const translated = translatedMap[term.lang];
            if (translated) {
                this.updatedTerms[term.id] = translated;
                translatedCount += 1;
                if (this.props.showSource) {
                    if (!translations[term.lang]) {
                        translations[term.lang] = {};
                    }
                    translations[term.lang][term.source] = translated;
                } else {
                    translations[term.lang] = translated;
                }
                // Keep original term.value for correct onSave diff logic.
                // Update visible input/textarea directly in the dialog.
                const el = this.el?.querySelector(`[data-id="${term.id}"]`);
                if (el) {
                    el.value = translated;
                    // trigger UI listeners consistently
                    el.dispatchEvent(new Event("change", { bubbles: true }));
                }
                term.value = translated;
            }
        }

        if (Object.keys(translations).length) {
            await this.orm.call(this.props.resModel, "update_field_translations", [
                [this.props.resId],
                this.props.fieldName,
                translations,
            ]);
            await this.props.onSave();
        }

        this.env.services.notification.add(
            _t("Auto translation saved for %s language(s).", translatedCount),
            { type: "success" }
        );
        this.props.close();
    },
});
