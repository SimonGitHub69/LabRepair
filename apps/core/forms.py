from decimal import Decimal

from django import forms
from django.contrib.auth.hashers import identify_hasher

from apps.core.models import ConfigurazioneMssql, ConfigurazionePC, ConfigurazioneProgramma, Stampante
from apps.pratiche.ddt_service import DDT_TRASPORTO_CHOICES, normalize_trasporto_a_cura


class ConfigurazioneMssqlForm(forms.ModelForm):
    class Meta:
        model = ConfigurazioneMssql
        fields = [
            "attiva",
            "autenticazione_windows",
            "server",
            "porta",
            "nome_database",
            "nome_database_cassa",
            "utente",
            "password",
            "prz_pvn_codice",
            "iva_id_cassa",
            "iva_aliquota_cassa",
            "note",
        ]
        widgets = {
            "attiva": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "autenticazione_windows": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "server": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "HOST\\ISTANZA oppure 192.168.1.10",
                }
            ),
            "porta": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "nome_database": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "Database prezzi / gestionale",
                }
            ),
            "nome_database_cassa": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "Database scontrini",
                }
            ),
            "utente": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "password": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "type": "password",
                    "autocomplete": "off",
                    "id": "id_mssql_password",
                }
            ),
            "prz_pvn_codice": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "TN",
                }
            ),
            "iva_id_cassa": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "placeholder": "10"}
            ),
            "iva_aliquota_cassa": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0"}
            ),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 3, "autocomplete": "off"}),
        }

    def __init__(self, *args, reveal_password=False, **kwargs):
        self.reveal_password = bool(reveal_password)
        super().__init__(*args, **kwargs)
        self.fields["password"].required = False
        if self.reveal_password and self.instance.pk and self.instance.password and not self.is_bound:
            # Solo amministratore: password salvata nel campo (mascherata + occhiolino).
            self.initial["password"] = self.instance.password
            self.fields["password"].widget.attrs.pop("placeholder", None)
        else:
            # Altri utenti: non esporre la password salvata nell'HTML.
            self.initial["password"] = ""
            if self.instance.pk and self.instance.password:
                self.fields["password"].widget.attrs["placeholder"] = (
                    "Password salvata: lascia vuoto per mantenerla"
                )

    def clean_password(self):
        password = (self.cleaned_data.get("password") or "").strip()
        if password:
            return password
        if self.instance.pk and self.instance.password:
            return self.instance.password
        return ""

    def clean(self):
        cleaned_data = super().clean()

        if cleaned_data.get("attiva"):
            required_fields = {
                "server": "Inserisci l'istanza server.",
                "nome_database": "Inserisci il database.",
            }
            if not cleaned_data.get("autenticazione_windows"):
                required_fields["utente"] = "Inserisci l'utente."
                required_fields["password"] = "Inserisci la password."

            for field_name, message in required_fields.items():
                if field_name == "password":
                    if not cleaned_data.get("autenticazione_windows") and not cleaned_data.get("password"):
                        self.add_error("password", message)
                elif not (cleaned_data.get(field_name) or "").strip():
                    self.add_error(field_name, message)

        if cleaned_data.get("iva_id_cassa") in (None, ""):
            cleaned_data["iva_id_cassa"] = 10
        if cleaned_data.get("iva_aliquota_cassa") is None:
            cleaned_data["iva_aliquota_cassa"] = Decimal("22.00")

        return cleaned_data

    def save(self, commit=True):
        obj = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            obj.password = password
        elif self.instance.pk and self.instance.password:
            obj.password = self.instance.password
        if commit:
            obj.save()
        return obj


def _is_password_hash(value):
    if not value:
        return False
    try:
        identify_hasher(value)
    except ValueError:
        return False
    return True


class ConfigurazioneProgrammaForm(forms.ModelForm):
    ddt_trasporto_a_cura = forms.ChoiceField(
        label="Trasporto a cura DDT predefinito",
        choices=DDT_TRASPORTO_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = ConfigurazioneProgramma
        fields = [
            "modalita_accettazione",
            "liste_righe_per_pagina",
            "barcode_iniziale",
            "webcam_tasto_scatto",
            "webcam_tasto_usa_foto",
            "webcam_tasto_nuovo_scatto",
            "comunicazioni_mostra_allegato",
            "comunicazioni_formato_data",
            "mailto_oggetto",
            "mailto_corpo",
            "ddt_sezionale",
            "ddt_numero_iniziale",
            "ddt_causale",
            "ddt_aspetto_beni",
            "ddt_trasporto_a_cura",
            "ddt_vettore",
            "password_elimina_riparazione",
            "privacy_testo_dichiarazione",
            "privacy_testo_diritti",
            "note",
        ]
        widgets = {
            "modalita_accettazione": forms.RadioSelect(
                attrs={"class": "form-check-input"},
            ),
            "liste_righe_per_pagina": forms.Select(attrs={"class": "form-select"}),
            "barcode_iniziale": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                    "step": "1",
                    "inputmode": "numeric",
                }
            ),
            "webcam_tasto_scatto": forms.Select(attrs={"class": "form-select"}),
            "webcam_tasto_usa_foto": forms.Select(attrs={"class": "form-select"}),
            "webcam_tasto_nuovo_scatto": forms.Select(attrs={"class": "form-select"}),
            "comunicazioni_mostra_allegato": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "comunicazioni_formato_data": forms.RadioSelect(attrs={"class": "form-check-input"}),
            "mailto_oggetto": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Riparazione {codice} - {cliente}",
                }
            ),
            "mailto_corpo": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": (
                        "Gentile {nome} {cognome},\n\n"
                        "la informiamo in merito alla riparazione {codice}."
                    ),
                }
            ),
            "ddt_sezionale": forms.TextInput(
                attrs={"class": "form-control text-uppercase", "maxlength": "10", "style": "max-width: 6rem;"}
            ),
            "ddt_numero_iniziale": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                    "step": "1",
                    "inputmode": "numeric",
                    "style": "max-width: 8rem;",
                }
            ),
            "ddt_causale": forms.TextInput(attrs={"class": "form-control"}),
            "ddt_aspetto_beni": forms.TextInput(attrs={"class": "form-control"}),
            "ddt_vettore": forms.TextInput(attrs={"class": "form-control"}),
            "password_elimina_riparazione": forms.PasswordInput(
                render_value=True,
                attrs={
                    "class": "form-control",
                    "autocomplete": "new-password",
                    "id": "id_password_elimina_riparazione",
                    "maxlength": "128",
                    "data-keep-editable": "1",
                },
            ),
            "privacy_testo_dichiarazione": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Il sottoscritto/a dichiara che gli oggetti sopra indicati NON sono "
                        "di illecita provenienza e di essere in possesso di tutti i diritti "
                        "atti alla riparazione/modifica degli stessi."
                    ),
                }
            ),
            "privacy_testo_diritti": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": (
                        "Per esercitare i diritti previsti all'art. 7 del Codice in materia di "
                        "protezione dei dati personali...\n"
                        "Ragione sociale, indirizzo, telefono, e-mail...\n"
                        "C/A del Responsabile del trattamento dati."
                    ),
                }
            ),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["password_elimina_riparazione"]
        field.required = False
        field.max_length = 128
        stored = ""
        if self.instance and self.instance.pk:
            stored = (self.instance.password_elimina_riparazione or "").strip()
        self.password_elimina_impostata = bool(stored)
        self.password_elimina_hash = _is_password_hash(stored)
        if not self.is_bound:
            if stored and not self.password_elimina_hash:
                self.initial["password_elimina_riparazione"] = stored
            else:
                self.initial["password_elimina_riparazione"] = ""
                if stored:
                    field.widget.attrs["placeholder"] = (
                        "Password impostata: scrivine una nuova per sostituirla"
                    )

    def clean_password_elimina_riparazione(self):
        return (self.cleaned_data.get("password_elimina_riparazione") or "").strip()

    def save(self, commit=True):
        raw = (self.cleaned_data.get("password_elimina_riparazione") or "").strip()
        previous = ""
        if self.instance and self.instance.pk:
            previous = (
                ConfigurazioneProgramma.objects.filter(pk=self.instance.pk)
                .values_list("password_elimina_riparazione", flat=True)
                .first()
                or ""
            )
        obj = super().save(commit=False)
        obj.password_elimina_riparazione = raw or previous
        if commit:
            obj.save()
            self.save_m2m()
        return obj

    def clean_ddt_trasporto_a_cura(self):
        return normalize_trasporto_a_cura(self.cleaned_data.get("ddt_trasporto_a_cura"))

    def clean(self):
        cleaned_data = super().clean()
        tasti = {
            "webcam_tasto_scatto": cleaned_data.get("webcam_tasto_scatto") or "",
            "webcam_tasto_usa_foto": cleaned_data.get("webcam_tasto_usa_foto") or "",
            "webcam_tasto_nuovo_scatto": cleaned_data.get("webcam_tasto_nuovo_scatto") or "",
        }
        assegnati = [(nome, valore) for nome, valore in tasti.items() if valore]
        valori = [valore for _, valore in assegnati]

        if len(valori) != len(set(valori)):
            duplicati = {valore for valore in valori if valori.count(valore) > 1}
            messaggio = f"Ogni tasto funzione deve essere univoco. Duplicati: {', '.join(sorted(duplicati))}."
            for nome, valore in assegnati:
                if valore in duplicati:
                    self.add_error(nome, messaggio)

        return cleaned_data


class ComandiVoceForm(forms.ModelForm):
    class Meta:
        model = ConfigurazioneProgramma
        fields = [
            "comandi_voce_attivi",
            "comandi_voce_lingua",
        ]
        widgets = {
            "comandi_voce_attivi": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "comandi_voce_lingua": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        from apps.core.voice_commands import (
            VOICE_COMMAND_DEFINITIONS,
            VOICE_DESTINATION_CHOICES,
            normalize_extra_commands,
            phrases_to_text,
            voice_commands_for_form,
        )

        super().__init__(*args, **kwargs)
        instance = getattr(self, "instance", None)
        stored = getattr(instance, "comandi_voce_mappa", None) if instance else None
        initial_map = voice_commands_for_form(stored)
        self.voice_command_fields = []
        for item in VOICE_COMMAND_DEFINITIONS:
            field_name = f"voce_{item['key']}"
            self.fields[field_name] = forms.CharField(
                label=item["label"],
                required=False,
                initial=initial_map.get(item["key"], phrases_to_text(item["defaults"])),
                help_text=item["hint"],
                widget=forms.TextInput(
                    attrs={
                        "class": "form-control",
                        "placeholder": phrases_to_text(item["defaults"]),
                        "autocomplete": "off",
                    }
                ),
            )
            self.voice_command_fields.append(
                {
                    "name": field_name,
                    "key": item["key"],
                    "label": item["label"],
                    "hint": item["hint"],
                    "field": self[field_name],
                }
            )

        extras = normalize_extra_commands(
            getattr(instance, "comandi_voce_extra", None) if instance else None
        )
        self.voice_extra_rows = extras
        self.voice_destination_choices = VOICE_DESTINATION_CHOICES

    def clean(self):
        from apps.core.voice_commands import (
            VOICE_BUILTIN_DESTINATION_KEYS,
            VOICE_COMMAND_DEFINITIONS,
            normalize_extra_commands,
            parse_voice_phrases,
            sanitize_internal_url,
        )

        cleaned_data = super().clean()

        mappa = {}
        for item in VOICE_COMMAND_DEFINITIONS:
            field_name = f"voce_{item['key']}"
            phrases = parse_voice_phrases(cleaned_data.get(field_name))
            mappa[item["key"]] = phrases or list(item["defaults"])
        cleaned_data["comandi_voce_mappa"] = mappa

        try:
            total = int(self.data.get("voce_extra_TOTAL_FORMS") or 0)
        except (TypeError, ValueError):
            total = 0
        extras = []
        for index in range(max(0, total)):
            prefix = f"voce_extra-{index}-"
            phrases = parse_voice_phrases(self.data.get(f"{prefix}frasi"))
            if not phrases:
                continue
            destinazione = (self.data.get(f"{prefix}destinazione") or "").strip()
            url = sanitize_internal_url(self.data.get(f"{prefix}url"))
            etichetta = " ".join(
                str(self.data.get(f"{prefix}etichetta") or "").split()
            ).strip()
            if destinazione == "url":
                if not url:
                    self.add_error(
                        None,
                        f"Comando personalizzato «{phrases[0]}»: indica un URL interno (es. /pratiche/operatori/).",
                    )
                    continue
            elif destinazione not in VOICE_BUILTIN_DESTINATION_KEYS:
                self.add_error(
                    None,
                    f"Comando personalizzato «{phrases[0]}»: destinazione non valida.",
                )
                continue
            extras.append(
                {
                    "frasi": phrases,
                    "destinazione": destinazione,
                    "url": url if destinazione == "url" else "",
                    "etichetta": etichetta,
                }
            )
        cleaned_data["comandi_voce_extra"] = normalize_extra_commands(extras)
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.comandi_voce_mappa = self.cleaned_data.get("comandi_voce_mappa") or {}
        instance.comandi_voce_extra = self.cleaned_data.get("comandi_voce_extra") or []
        if commit:
            instance.save()
        return instance


class AnyValueMultipleChoiceField(forms.MultipleChoiceField):
    """Accetta valori anche se non ancora presenti nelle choices (agent client)."""

    def valid_value(self, value):
        return bool(str(value or "").strip())


class ConfigurazionePCForm(forms.ModelForm):
    stampanti = AnyValueMultipleChoiceField(
        label="Stampanti",
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        help_text="Stampanti da collegare a questa postazione (rileva dal PC client se serve).",
    )

    class Meta:
        model = ConfigurazionePC
        fields = [
            "nome_pc",
            "descrizione",
            "negozio_default",
            "layout_stile",
            "layout_alto_contrasto",
            "busta_stampa_senza_anteprima",
            "busta_stampa_salva_scheda",
            "busta_stampa_torna_elenco",
            "pratica_stato_radio",
            "pratica_tasto_salva",
            "pratica_tasto_annulla",
            "pratica_tasto_stampa_busta",
            "pratica_tasto_stampa_privacy",
            "pratica_tasto_riparatore",
            "pratica_tasto_tipo_oggetto",
            "stampanti",
            "note",
        ]
        widgets = {
            "nome_pc": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "Es. DESKTOP-PISTOIA01",
                }
            ),
            "descrizione": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "Es. Cassa 1 Pistoia",
                }
            ),
            "negozio_default": forms.Select(attrs={"class": "form-select"}),
            "layout_stile": forms.RadioSelect(attrs={"class": "form-check-input"}),
            "layout_alto_contrasto": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "busta_stampa_senza_anteprima": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "busta_stampa_salva_scheda": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "busta_stampa_torna_elenco": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "pratica_stato_radio": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "pratica_tasto_salva": forms.Select(attrs={"class": "form-select"}),
            "pratica_tasto_annulla": forms.Select(attrs={"class": "form-select"}),
            "pratica_tasto_stampa_busta": forms.Select(attrs={"class": "form-select"}),
            "pratica_tasto_stampa_privacy": forms.Select(attrs={"class": "form-select"}),
            "pratica_tasto_riparatore": forms.Select(attrs={"class": "form-select"}),
            "pratica_tasto_tipo_oggetto": forms.Select(attrs={"class": "form-select"}),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 3, "autocomplete": "off"}),
        }

    def __init__(self, *args, nome_pc_readonly=False, forced_nome_pc="", printer_choices=None, **kwargs):
        from apps.core.printers import normalize_stampanti

        super().__init__(*args, **kwargs)
        self.nome_pc_readonly = bool(nome_pc_readonly)
        self.forced_nome_pc = (forced_nome_pc or "").strip()
        if self.nome_pc_readonly:
            self.fields["nome_pc"].widget.attrs.update(
                {
                    "readonly": True,
                    "class": "form-control-plaintext border rounded px-2 bg-secondary-lt",
                }
            )
            if self.forced_nome_pc:
                self.fields["nome_pc"].initial = self.forced_nome_pc

        choices = []
        seen = set()
        for item in printer_choices or []:
            if isinstance(item, (list, tuple)) and len(item) >= 1:
                nome = str(item[0] or "").strip()
                label = str(item[1] if len(item) > 1 else item[0] or "").strip() or nome
            elif isinstance(item, dict):
                nome = str(item.get("nome") or "").strip()
                porta = str(item.get("porta") or "").strip()
                predefinita = bool(item.get("predefinita"))
                label = nome
                if porta:
                    label = f"{nome} ({porta})"
                if predefinita:
                    label = f"{label} — predefinita"
            else:
                nome = str(item or "").strip()
                label = nome
            if not nome or nome.casefold() in seen:
                continue
            seen.add(nome.casefold())
            choices.append((nome, label))

        saved = normalize_stampanti(getattr(self.instance, "stampanti", None))
        for nome in saved:
            if nome.casefold() not in seen:
                seen.add(nome.casefold())
                choices.append((nome, f"{nome} (non più rilevata)"))

        self.fields["stampanti"].choices = choices
        if not self.is_bound:
            if saved:
                self.fields["stampanti"].initial = saved
            elif choices:
                # Nessuna stampante salvata: proponi tutte quelle rilevate sul sistema.
                self.fields["stampanti"].initial = [value for value, _label in choices]

    def clean_nome_pc(self):
        if self.nome_pc_readonly and self.forced_nome_pc:
            nome = self.forced_nome_pc
        elif self.nome_pc_readonly and self.instance and self.instance.pk:
            nome = (self.instance.nome_pc or "").strip()
        else:
            nome = (self.cleaned_data.get("nome_pc") or "").strip()
        if not nome:
            raise forms.ValidationError("Indicare il nome fisico del PC.")
        qs = ConfigurazionePC.objects.filter(is_active=True, nome_pc__iexact=nome)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Esiste già una postazione con questo nome PC.")
        return nome

    def clean_stampanti(self):
        from apps.core.printers import normalize_stampanti

        return normalize_stampanti(self.cleaned_data.get("stampanti"))

    def clean(self):
        cleaned_data = super().clean()
        tasti = {
            "pratica_tasto_salva": cleaned_data.get("pratica_tasto_salva") or "",
            "pratica_tasto_annulla": cleaned_data.get("pratica_tasto_annulla") or "",
            "pratica_tasto_stampa_busta": cleaned_data.get("pratica_tasto_stampa_busta") or "",
            "pratica_tasto_stampa_privacy": cleaned_data.get("pratica_tasto_stampa_privacy")
            or "",
            "pratica_tasto_riparatore": cleaned_data.get("pratica_tasto_riparatore") or "",
            "pratica_tasto_tipo_oggetto": cleaned_data.get("pratica_tasto_tipo_oggetto")
            or "",
        }
        assegnati = [(nome, valore) for nome, valore in tasti.items() if valore]
        valori = [valore for _, valore in assegnati]
        if len(valori) != len(set(valori)):
            duplicati = {valore for valore in valori if valori.count(valore) > 1}
            messaggio = (
                "Ogni scorciatoia della maschera riparazione deve essere univoca. "
                f"Duplicati: {', '.join(sorted(duplicati))}."
            )
            for nome, valore in assegnati:
                if valore in duplicati:
                    self.add_error(nome, messaggio)
        return cleaned_data


class StampanteForm(forms.ModelForm):
    class Meta:
        model = Stampante
        fields = [
            "descrizione",
            "stampante_buste",
            "gap_busta_superiore",
            "gap_busta_inferiore",
            "note",
        ]
        widgets = {
            "descrizione": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "placeholder": "Es. Stampante buste cassa 1",
                }
            ),
            "stampante_buste": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "gap_busta_superiore": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "placeholder": "0.00",
                }
            ),
            "gap_busta_inferiore": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "placeholder": "0.00",
                }
            ),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 3, "autocomplete": "off"}),
        }

    def clean_gap_busta_superiore(self):
        return self._clean_gap("gap_busta_superiore")

    def clean_gap_busta_inferiore(self):
        return self._clean_gap("gap_busta_inferiore")

    def _clean_gap(self, field_name):
        from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

        value = self.cleaned_data.get(field_name)
        if value is None:
            return Decimal("0.00")
        try:
            quantized = Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise forms.ValidationError("Inserire un numero con due decimali.") from exc
        return quantized
