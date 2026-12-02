from django.contrib import admin

from apps.core.models import (
    Azienda,
    ConfigurazioneMssql,
    ConfigurazionePC,
    ConfigurazioneProgramma,
    Negozio,
    Stampante,
)


@admin.register(Negozio)
class NegozioAdmin(admin.ModelAdmin):
    list_display = (
        "codice",
        "denominazione",
        "comune",
        "provincia",
        "prefisso_pratica",
        "localita_privacy",
        "ddt_sezionale",
        "ddt_numero_iniziale",
        "ordine",
        "is_active",
    )
    search_fields = ("codice", "denominazione", "localita_privacy", "indirizzo", "comune")
    list_filter = ("is_active", "provincia")
    ordering = ("ordine", "codice")


@admin.register(Azienda)
class AziendaAdmin(admin.ModelAdmin):
    list_display = (
        "ragione_sociale",
        "partita_iva",
        "email",
        "comune",
        "is_active",
    )
    search_fields = (
        "ragione_sociale",
        "partita_iva",
        "codice_fiscale",
        "email",
        "pec",
        "comune",
    )
    list_filter = ("is_active", "provincia")


@admin.register(ConfigurazioneMssql)
class ConfigurazioneMssqlAdmin(admin.ModelAdmin):
    list_display = ("server", "nome_database", "nome_database_cassa", "utente", "attiva", "is_active")
    list_filter = ("attiva", "is_active")


@admin.register(ConfigurazionePC)
class ConfigurazionePCAdmin(admin.ModelAdmin):
    list_display = (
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
        "stampanti_count",
        "is_active",
    )
    search_fields = ("nome_pc", "descrizione")
    list_filter = (
        "negozio_default",
        "layout_stile",
        "layout_alto_contrasto",
        "busta_stampa_senza_anteprima",
        "busta_stampa_salva_scheda",
        "busta_stampa_torna_elenco",
        "pratica_stato_radio",
        "is_active",
    )

    @admin.display(description="Stampanti")
    def stampanti_count(self, obj):
        return len(obj.stampanti_elenco)


@admin.register(Stampante)
class StampanteAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "configurazione_pc",
        "descrizione",
        "gap_busta_superiore",
        "gap_busta_inferiore",
        "predefinita",
        "stampante_buste",
        "is_active",
    )
    search_fields = ("nome", "descrizione", "porta", "driver")
    list_filter = ("configurazione_pc", "predefinita", "stampante_buste", "is_active")


@admin.register(ConfigurazioneProgramma)
class ConfigurazioneProgrammaAdmin(admin.ModelAdmin):
    list_display = (
        "modalita_accettazione",
        "layout_stile",
        "liste_righe_per_pagina",
        "comandi_voce_attivi",
        "barcode_iniziale",
        "webcam_tasto_scatto",
        "webcam_tasto_usa_foto",
        "webcam_tasto_nuovo_scatto",
        "is_active",
    )
    list_filter = ("modalita_accettazione", "layout_stile", "comandi_voce_attivi", "is_active")
    exclude = ("password_elimina_riparazione",)