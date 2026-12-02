from datetime import date, timedelta
from types import SimpleNamespace
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Permission
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.anagrafiche.models import Anagrafica
from apps.core.models import ConfigurazioneProgramma
from apps.pratiche.forms import PraticaForm
from apps.pratiche.gs_articoli import format_gs_descrizione
from apps.pratiche.models import Operatore, Pratica, StudioTecnico, TipoOggetto


class ClienteContattiUpdateTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="op", password="op")
        self.client.force_login(self.user)
        session = self.client.session
        session["negozio"] = "PT"
        session.save()
        self.cliente = Anagrafica.objects.create(
            tipo=Anagrafica.Tipo.CLIENTE,
            cognome="ROSSI",
            nome="Mario",
            telefono="0573000000",
            cellulare="3330000000",
            email="old@example.com",
        )
        self.pratica = Pratica.objects.create(
            codice="T-CONTATTI-1",
            negozio="PT",
            cliente=self.cliente,
            referente_cognome="ROSSI",
            referente_nome="Mario",
            referente_telefono="0573000000",
            referente_cellulare="3330000000",
            referente_email="old@example.com",
            busta_stampata_il=timezone.now(),
        )

    def test_aggiorna_solo_recapiti_anche_con_testata_bloccata(self):
        url = reverse("pratiche:cliente_contatti_update", kwargs={"pk": self.cliente.pk})
        response = self.client.post(
            url,
            {
                "telefono": "0573111111",
                "cellulare": "3331111111",
                "email": "nuovo@example.com",
                "pratica": self.pratica.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"])
        self.cliente.refresh_from_db()
        self.pratica.refresh_from_db()
        self.assertEqual(self.cliente.telefono, "0573111111")
        self.assertEqual(self.cliente.cellulare, "3331111111")
        self.assertEqual(self.cliente.email, "nuovo@example.com")
        self.assertEqual(self.cliente.cognome, "ROSSI")
        self.assertEqual(self.cliente.nome, "Mario")
        self.assertEqual(self.pratica.referente_telefono, "0573111111")
        self.assertEqual(self.pratica.referente_cellulare, "3331111111")
        self.assertEqual(self.pratica.referente_email, "nuovo@example.com")
        self.assertEqual(self.pratica.referente_cognome, "ROSSI")
        self.assertEqual(self.pratica.referente_nome, "Mario")

    def test_email_non_valida_non_salva(self):
        url = reverse("pratiche:cliente_contatti_update", kwargs={"pk": self.cliente.pk})
        response = self.client.post(
            url,
            {
                "telefono": "0573111111",
                "cellulare": "",
                "email": "non-valida",
                "pratica": self.pratica.pk,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.cliente.refresh_from_db()
        self.assertEqual(self.cliente.email, "old@example.com")
        self.assertEqual(self.cliente.telefono, "0573000000")

    def test_scheda_mostra_modifica_cliente(self):
        url = reverse("pratiche:pratica_update", kwargs={"pk": self.pratica.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Modifica Cliente")
        self.assertContains(response, "clienteContattiTelefono")
        self.assertContains(response, "clienteContattiCellulare")
        self.assertContains(response, "clienteContattiEmail")


class OperatoreMancanteSuTestataBloccataTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="op2", password="op")
        self.client.force_login(self.user)
        session = self.client.session
        session["negozio"] = "PT"
        session.save()
        self.tipo = TipoOggetto.objects.create(denominazione="Anello test op", um="gr")
        self.operatore = Operatore.objects.create(nominativo="Mario Test")
        self.altro = Operatore.objects.create(nominativo="Luigi Test")
        self.cliente = Anagrafica.objects.create(
            tipo=Anagrafica.Tipo.CLIENTE,
            cognome="ROSSI",
            nome="Mario",
            cellulare="3330000000",
        )
        today = timezone.localdate()
        self.pratica = Pratica.objects.create(
            codice="T-NO-OP",
            negozio="PT",
            cliente=self.cliente,
            referente_cognome="ROSSI",
            referente_nome="Mario",
            referente_cellulare="3330000000",
            tipo_oggetto=self.tipo,
            descrizione="Anello di prova",
            data_apertura=today,
            data_scadenza=today + timedelta(days=7),
            busta_stampata_il=timezone.now(),
        )

    def _data(self, operatore_id):
        pratica = self.pratica
        return {
            "operatore": str(operatore_id),
            "cliente": str(self.cliente.pk),
            "referente_cognome": pratica.referente_cognome,
            "referente_nome": pratica.referente_nome,
            "referente_telefono": "",
            "referente_cellulare": pratica.referente_cellulare,
            "referente_email": "",
            "riparatore": "",
            "centro_assistenza": "",
            "data_apertura": pratica.data_apertura.isoformat(),
            "tipologia": pratica.tipologia,
            "tipo_oggetto": str(self.tipo.pk),
            "descrizione": pratica.descrizione,
            "data_scadenza": pratica.data_scadenza.isoformat(),
            "peso_grammi": "0",
            "tipo_metallo": "",
            "stato": pratica.stato,
            "priorita": pratica.priorita,
            "data_riparatore": "",
            "data_rientro": "",
            "costo_lavorazione": "0",
            "costo_materiale": "0",
            "oro_aggiunto": "0",
            "prezzo_unita": "0",
            "prezzo_al": "0",
            "prezzo_pagato": "0",
            "numero_scontrino": "",
            "data_vendita": "",
        }

    def test_apertura_operatore_editabile_solo_se_manca(self):
        url = reverse("pratiche:pratica_update", kwargs={"pk": self.pratica.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.fields["operatore"].disabled)
        self.assertTrue(form.fields["referente_cognome"].disabled)
        self.assertContains(response, "puoi inserirlo anche con la busta già stampata")

    def test_salva_operatore_mancante_con_busta_stampata(self):
        form = PraticaForm(self._data(self.operatore.pk), instance=self.pratica)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.pratica.refresh_from_db()
        self.assertEqual(self.pratica.operatore_id, self.operatore.pk)
        self.assertEqual(self.pratica.referente_cognome, "ROSSI")

    def test_operatore_gia_presente_non_si_cambia(self):
        self.pratica.operatore = self.operatore
        self.pratica.save(update_fields=["operatore"])
        form = PraticaForm(self._data(self.altro.pk), instance=self.pratica)
        self.assertTrue(form.fields["operatore"].disabled)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.pratica.refresh_from_db()
        self.assertEqual(self.pratica.operatore_id, self.operatore.pk)


class ComunicazioneSalvataggioJsonTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="op3", password="op")
        self.client.force_login(self.user)
        session = self.client.session
        session["negozio"] = "PT"
        session.save()
        self.pratica = Pratica.objects.create(
            codice="T-COM-1",
            negozio="PT",
            referente_cognome="ROSSI",
            referente_nome="Mario",
            referente_cellulare="3330000000",
            descrizione="Anello",
        )

    def test_salva_comunicazione_json_per_scorciatoia(self):
        url = reverse("pratiche:comunicazione_create", kwargs={"pratica_pk": self.pratica.pk})
        quando = timezone.localtime().replace(second=0, microsecond=0)
        response = self.client.post(
            url,
            {
                "descrizione": "Nota scritta insieme alla scheda",
                "data_ora": quando.strftime("%Y-%m-%dT%H:%M"),
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(
            self.pratica.comunicazioni.filter(is_active=True).count(),
            1,
        )
        self.assertEqual(
            self.pratica.comunicazioni.get().descrizione,
            "Nota scritta insieme alla scheda",
        )

    def test_comunicazione_vuota_non_salva(self):
        url = reverse("pratiche:comunicazione_create", kwargs={"pratica_pk": self.pratica.pk})
        response = self.client.post(
            url,
            {"descrizione": "", "data_ora": ""},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])
        self.assertEqual(self.pratica.comunicazioni.count(), 0)


class GsDescrizioneTests(SimpleTestCase):
    def test_prz_descr_senza_caratteri_di_controllo(self):
        pratica = SimpleNamespace(
            tipo_oggetto_id=1,
            tipo_oggetto=SimpleNamespace(denominazione="Anello"),
            descrizione="oro\r\n18kt\tcon\x00pietra\u2028e accento è",
            titolo="",
        )
        text = format_gs_descrizione(pratica)
        self.assertNotIn("\r", text)
        self.assertNotIn("\n", text)
        self.assertNotIn("\t", text)
        self.assertNotIn("\x00", text)
        self.assertNotIn("\u2028", text)
        self.assertEqual(text, "Anello - oro 18kt con pietra e accento è")
        self.assertLessEqual(len(text), 50)


class CentroAssistenzaOpzionaleTests(TestCase):
    def test_assistenza_senza_centro_e_valida(self):
        operatore = Operatore.objects.create(nominativo="Op Centro")
        tipo = TipoOggetto.objects.create(denominazione="Orologio test", um="pz")
        assistenza = StudioTecnico.objects.create(denominazione="ASSISTENZA")
        today = timezone.localdate()
        form = PraticaForm(
            data={
                "operatore": str(operatore.pk),
                "cliente": "",
                "referente_cognome": "VERDI",
                "referente_nome": "Luca",
                "referente_telefono": "",
                "referente_cellulare": "3339998877",
                "referente_email": "",
                "forza_senza_telefono": "",
                "riparatore": str(assistenza.pk),
                "centro_assistenza": "",
                "data_apertura": today.isoformat(),
                "tipologia": Pratica.Tipologia.NON_PREZIOSO,
                "tipo_oggetto": str(tipo.pk),
                "descrizione": "Prova senza centro",
                "data_scadenza": (today + timedelta(days=3)).isoformat(),
                "peso_grammi": "0",
                "tipo_metallo": "",
                "stato": Pratica.Stato.ACCETTAZIONE,
                "priorita": Pratica.Priorita.NORMALE,
                "data_riparatore": "",
                "data_rientro": "",
                "costo_lavorazione": "0",
                "costo_materiale": "0",
                "oro_aggiunto": "0",
                "prezzo_unita": "0",
                "prezzo_al": "0",
                "prezzo_pagato": "0",
                "numero_scontrino": "",
                "senza_spesa": "",
                "data_vendita": "",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.cleaned_data.get("centro_assistenza"))
        self.assertEqual(form.cleaned_data["riparatore"], assistenza)


class MetalloAttivaPreziosoTests(TestCase):
    def test_oro_imposta_tipologia_prezioso(self):
        operatore = Operatore.objects.create(nominativo="Op Metallo")
        tipo = TipoOggetto.objects.create(denominazione="Anello test", um="pz")
        today = timezone.localdate()
        form = PraticaForm(
            data={
                "operatore": str(operatore.pk),
                "cliente": "",
                "referente_cognome": "BIANCHI",
                "referente_nome": "Anna",
                "referente_telefono": "",
                "referente_cellulare": "3331112233",
                "referente_email": "",
                "forza_senza_telefono": "",
                "riparatore": "",
                "centro_assistenza": "",
                "data_apertura": today.isoformat(),
                "tipologia": Pratica.Tipologia.NON_PREZIOSO,
                "tipo_oggetto": str(tipo.pk),
                "descrizione": "Anello oro",
                "data_scadenza": (today + timedelta(days=3)).isoformat(),
                "peso_grammi": "2.50",
                "tipo_metallo": Pratica.TipoMetallo.ORO,
                "stato": Pratica.Stato.ACCETTAZIONE,
                "priorita": Pratica.Priorita.NORMALE,
                "data_riparatore": "",
                "data_rientro": "",
                "costo_lavorazione": "0",
                "costo_materiale": "0",
                "oro_aggiunto": "0",
                "prezzo_unita": "0",
                "prezzo_al": "0",
                "prezzo_pagato": "0",
                "numero_scontrino": "",
                "senza_spesa": "",
                "data_vendita": "",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["tipologia"], Pratica.Tipologia.PREZIOSO)
        self.assertEqual(form.cleaned_data["tipo_metallo"], Pratica.TipoMetallo.ORO)


class EliminazioneRiparazionePasswordTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="delop", password="op")
        self.client.force_login(self.user)
        session = self.client.session
        session["negozio"] = "PT"
        session.save()
        self.pratica = Pratica.objects.create(codice="T-DEL-1", negozio="PT")
        self.url = reverse("pratiche:pratica_delete", kwargs={"pk": self.pratica.pk})

    def _config(self, password=""):
        config = ConfigurazioneProgramma.get_solo()
        config.password_elimina_riparazione = make_password(password) if password else ""
        config.save(update_fields=["password_elimina_riparazione"])
        return config

    def test_senza_password_configurata_non_elimina(self):
        self._config("")
        response = self.client.post(self.url, {"password_elimina": "qualsiasi"})
        self.assertEqual(response.status_code, 302)
        seguito = self.client.get(response.url)
        self.assertContains(seguito, "Password errata.")
        self.assertNotContains(seguito, "Imposta la password di eliminazione")
        self.pratica.refresh_from_db()
        self.assertTrue(self.pratica.is_active)

    def test_password_errata_non_elimina(self):
        self._config("segreto")
        response = self.client.post(
            self.url,
            {"password_elimina": "sbagliata"},
            HTTP_REFERER="http://testserver/pratiche/?stato=accettazione",
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("elimina_errore=password", response.url)
        self.assertIn("stato=accettazione", response.url)
        seguito = self.client.get(response.url)
        self.assertContains(seguito, "Password errata.")
        self.assertNotContains(seguito, "Imposta la password di eliminazione")
        self.assertContains(seguito, 'id="deletePraticaModal"')
        self.assertNotContains(seguito, 'id="deletePraticaModal" hidden')
        self.pratica.refresh_from_db()
        self.assertTrue(self.pratica.is_active)

    def test_password_errata_ajax_mostra_messaggio(self):
        self._config("segreto")
        response = self.client.post(
            self.url,
            {"password_elimina": "sbagliata"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["message"], "Password errata.")
        self.pratica.refresh_from_db()
        self.assertTrue(self.pratica.is_active)

    def test_password_corretta_elimina(self):
        self._config("segreto")
        response = self.client.post(self.url, {"password_elimina": "segreto"})
        self.assertRedirects(response, reverse("pratiche:pratica_list"))
        self.pratica.refresh_from_db()
        self.assertFalse(self.pratica.is_active)

    def test_elenco_chiede_la_password(self):
        response = self.client.get(reverse("pratiche:pratica_list"))
        self.assertContains(response, 'name="password_elimina"')
        self.assertNotContains(response, "Password configurata in Parametri programma.")

    def test_parametri_salvano_hash_e_mantengono_se_vuoto(self):
        perm = Permission.objects.get(codename="access_parametri_programma")
        self.user.user_permissions.add(perm)
        url = reverse("agenda:configurazione_programma")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        data = {"action": "save"}
        for name in form.fields:
            value = form[name].value()
            if isinstance(value, bool):
                if value:
                    data[name] = "on"
                continue
            data[name] = "" if value is None else value
        data["password_elimina_riparazione"] = "segreto"
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        config = ConfigurazioneProgramma.get_solo()
        self.assertEqual(config.password_elimina_riparazione, "segreto")
        self.assertTrue(config.verifica_password_elimina("segreto"))
        pagina = self.client.get(url)
        self.assertContains(pagina, "Password di eliminazione impostata.")
        self.assertContains(pagina, 'value="segreto"')

        data["password_elimina_riparazione"] = ""
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        config.refresh_from_db()
        self.assertTrue(config.verifica_password_elimina("segreto"))


class PraticaListInterventoFilterTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="list_op", password="op")
        self.client.force_login(self.user)
        session = self.client.session
        session["negozio"] = "PT"
        session.save()
        self.dentro = Pratica.objects.create(
            codice="INT-IN",
            negozio="PT",
            data_apertura=date(2026, 10, 5),
            descrizione="Dentro",
        )
        self.fuori = Pratica.objects.create(
            codice="INT-OUT",
            negozio="PT",
            data_apertura=date(2026, 11, 1),
            descrizione="Fuori",
        )

    def test_filtro_intervento_da_a(self):
        response = self.client.get(
            reverse("pratiche:pratica_list"),
            {"intervento_dal": "2026-10-01", "intervento_al": "2026-10-31", "negozio": "PT"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "name=\"intervento_dal\"")
        self.assertContains(response, "name=\"intervento_al\"")
        self.assertContains(response, "INT-IN")
        self.assertNotContains(response, "INT-OUT")
        self.assertContains(response, "Intervento da")
        self.assertContains(response, "01/10/2026")

    def test_modifica_preserva_filtri_in_next(self):
        response = self.client.get(
            reverse("pratiche:pratica_list"),
            {"intervento_dal": "2026-10-01", "intervento_al": "2026-10-31", "negozio": "PT"},
        )
        self.assertEqual(response.status_code, 200)
        list_return = response.context["list_return_url"]
        self.assertIn("intervento_dal=2026-10-01", list_return)
        edit_url = (
            reverse("pratiche:pratica_update", kwargs={"pk": self.dentro.pk})
            + "?next="
            + quote(list_return)
        )
        edit = self.client.get(edit_url)
        self.assertEqual(edit.status_code, 200)
        self.assertEqual(edit.context["cancel_url"], list_return)
        self.assertContains(edit, 'name="next"')
