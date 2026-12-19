import io
import unittest
import zipfile

from agenda import draft_agenda
import test_archive


class AgendaTest(unittest.TestCase):
    def item(self, seq, text):
        return {"seq": seq, "text": text}

    def test_keeps_exact_quote_and_order(self):
        rows = [self.item(1, "Próximo assunto: revisar o orçamento anual."),
                self.item(2, "Ficou decidido enviar o novo orçamento no sábado."),
                self.item(3, "Ficou decidido enviar o novo orçamento no sábado.")]
        self.assertEqual(draft_agenda(rows, "pt"), [
            {"kind": "topic", **rows[0]}, {"kind": "action", **rows[1]}])

    def test_language_follows_speech(self):
        es = [self.item(1, "Próximos pasos: revisar el informe."),
              self.item(2, "Hablemos sobre el evento anual.")]
        self.assertEqual([x["kind"] for x in draft_agenda(es, "es")], ["action","topic"])
        en = [self.item(1, "We agreed to open the library on Saturday.")]
        self.assertEqual(draft_agenda(en,"en")[0]["seq"],1)
        self.assertEqual(draft_agenda(en,"es"),[])
        self.assertEqual(draft_agenda(en,"fr"),[])

    def test_questions_negations_and_incomplete_cues(self):
        rows=[self.item(1,"We will not release the report."),
              self.item(2,"We agreed to share it?"),
              self.item(3,"Next steps."),
              self.item(4,"We need to review the outline, maybe."),
              self.item(5,"Yesterday we agreed to look around.")]
        self.assertEqual(draft_agenda(rows,"en"),[])


class AgendaExportTest(unittest.TestCase):
    def test_draft_recomputes_but_does_not_become_decision_or_export_by_default(self):
        fixture=test_archive.LocalFlow()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        m=fixture.ready()
        a=fixture.a
        a.edit(m,1,"Ficou decidido enviar o novo relatório.")
        detail=a.detail(m)
        self.assertEqual(detail["agenda"][0]["seq"],1)
        self.assertEqual(detail["decisions"],[])
        for opt in (False,True):
            with zipfile.ZipFile(io.BytesIO(a.export(m,"en",agenda=opt))) as z:
                self.assertEqual(z.namelist(),["Minutes.md"])
                body=z.read("Minutes.md").decode()
                self.assertEqual("Agenda draft — unconfirmed" in body,opt)
                if opt:
                    self.assertIn("[#1 · 00:00.250](#source-1)",body)
        a.edit(m,1,"Ficou decidido não enviar o relatório.")
        self.assertEqual(a.detail(m)["agenda"],[])
