from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.anagrafiche.models import Anagrafica
from apps.pratiche.ddt_service import (
    DDT_TRASPORTO_CHOICES,
    DDT_TRASPORTO_DESTINATARIO,
    DDT_TRASPORTO_MITTENTE,
    DDT_TRASPORTO_VETTORE,
    buste_aperte_queryset,
    buste_per_ddt_create,
    buste_senza_centro_queryset,
    create_ddt,
    normalize_trasporto_a_cura,
)
from apps.pratiche.forms import DdtCreateForm, DdtUpdateForm
from apps.pratiche.models import Pratica, StudioTecnico, TipoOggetto


class DdtBusteSenzaCentroTests(TestCase):
    def setUp(self):
        self.tipo = TipoOggetto.objects.create(denominazione="Anello DDT", um="gr")
        self.assistenza = StudioTecnico.objects.create(denominazione="ASSISTENZA")
        self.altro_riparatore = StudioTecnico.objects.create(denominazione="LABORATORIO X")
        self.centro = Anagrafica.objects.create(
            tipo=Anagrafica.Tipo.CENTRO_ASSISTENZA,
            ragione_sociale="Centro Test DDT",
        )
        today = timezone.localdate()
        self.con_centro = Pratica.objects.create(
            codice="DDT-C-1",
            negozio="PT",
            centro_assistenza=self.centro,
            riparatore=self.assistenza,
            tipo_oggetto=self.tipo,
            descrizione="Con centro",
            data_apertura=today,
            data_scadenza=today + timedelta(days=3),
            stato=Pratica.Stato.ACCETTAZIONE,
        )
        self.senza_centro = Pratica.objects.create(
            codice="DDT-S-1",
            negozio="PT",
            riparatore=self.assistenza,
            tipo_oggetto=self.tipo,
            descrizione="Senza centro",
            data_apertura=today,
            data_scadenza=today + timedelta(days=3),
            stato=Pratica.Stato.ACCETTAZIONE,
        )
        self.altro_riparatore_pratica = Pratica.objects.create(
            codice="DDT-ALTRO-1",
            negozio="PT",
            centro_assistenza=self.centro,
            riparatore=self.altro_riparatore,
            tipo_oggetto=self.tipo,
            descrizione="Altro riparatore",
            data_apertura=today,
            data_scadenza=today + timedelta(days=3),
            stato=Pratica.Stato.ACCETTAZIONE,
        )
        self.in_consegna = Pratica.objects.create(
            codice="DDT-IC-1",
            negozio="PT",
            riparatore=self.assistenza,
            tipo_oggetto=self.tipo,
            descrizione="In consegna",
            data_apertura=today,
            data_scadenza=today + timedelta(days=3),
            stato=Pratica.Stato.IN_CONSEGNA,
        )
        self.evasa = Pratica.objects.create(
            codice="DDT-E-1",
            negozio="PT",
            riparatore=self.assistenza,
            tipo_oggetto=self.tipo,
            descrizione="Evasa",
            data_apertura=today,
            data_scadenza=today + timedelta(days=3),
            stato=Pratica.Stato.EVASA,
        )

    def test_senza_centro_incluse_e_stati_esclusi(self):
        senza = list(buste_senza_centro_queryset().values_list("codice", flat=True))
        self.assertIn("DDT-S-1", senza)
        self.assertNotIn("DDT-C-1", senza)
        self.assertNotIn("DDT-IC-1", senza)
        self.assertNotIn("DDT-E-1", senza)

        codici = [p.codice for p in buste_per_ddt_create(self.centro.pk)]
        self.assertIn("DDT-C-1", codici)
        self.assertIn("DDT-S-1", codici)
        self.assertNotIn("DDT-IC-1", codici)
        self.assertNotIn("DDT-E-1", codici)

        aperte = list(buste_aperte_queryset().values_list("codice", flat=True))
        self.assertNotIn("DDT-IC-1", aperte)
        self.assertNotIn("DDT-E-1", aperte)
        self.assertNotIn("DDT-ALTRO-1", aperte)
        self.assertIn("DDT-C-1", aperte)
        self.assertNotIn("DDT-ALTRO-1", codici)

    def test_create_ddt_assegna_centro_alle_buste_senza_centro(self):
        self.assertIsNone(self.senza_centro.centro_assistenza_id)
        ddt = create_ddt(
            centro_assistenza=self.centro,
            pratiche=[self.senza_centro],
            negozio="PT",
        )
        self.senza_centro.refresh_from_db()
        self.assertEqual(self.senza_centro.centro_assistenza_id, self.centro.pk)
        self.assertEqual(self.senza_centro.ddt_numero, ddt.numero_display)
        self.assertEqual(self.senza_centro.stato, Pratica.Stato.RIPARATORE)

    def test_trasporto_a_cura_normalizza_e_combo(self):
        self.assertEqual(normalize_trasporto_a_cura(None), DDT_TRASPORTO_VETTORE)
        self.assertEqual(normalize_trasporto_a_cura(""), "")
        self.assertEqual(normalize_trasporto_a_cura("mittente"), DDT_TRASPORTO_MITTENTE)
        self.assertEqual(
            normalize_trasporto_a_cura("DESTINATARIO"), DDT_TRASPORTO_DESTINATARIO
        )
        self.assertEqual(normalize_trasporto_a_cura("altro"), DDT_TRASPORTO_VETTORE)
        create_choices = list(DdtCreateForm.base_fields["trasporto_a_cura"].choices)
        update_choices = list(DdtUpdateForm.base_fields["trasporto_a_cura"].choices)
        self.assertEqual(create_choices, list(DDT_TRASPORTO_CHOICES))
        self.assertEqual(update_choices, list(DDT_TRASPORTO_CHOICES))
        ddt = create_ddt(
            centro_assistenza=self.centro,
            pratiche=[self.con_centro],
            negozio="PT",
            trasporto_a_cura="mittente",
        )
        self.assertEqual(ddt.trasporto_a_cura, DDT_TRASPORTO_MITTENTE)
