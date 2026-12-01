from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from pptx import Presentation

from backend.app.exporter import export_pptx


class ExportTests(TestCase):
    def model(self):
        return {
            "title": "Renewable energy",
            "theme": "Professional",
            "slides": [
                {
                    "layout": "title",
                    "title": "Renewable energy",
                    "subtitle": "Annual summary",
                    "content": [],
                },
                {
                    "layout": "bullet_points",
                    "title": "Generation",
                    "content": ["Solar supplied 72 GWh."],
                    "source_references": ["Energy report, page 4"],
                    "notes": "Review the reporting period.",
                },
                {
                    "layout": "comparison",
                    "title": "Generation by source",
                    "content": ["Wind supplied 94 GWh.", "Solar supplied 72 GWh."],
                },
                {
                    "layout": "chart",
                    "title": "Output",
                    "content": [],
                    "chart": {
                        "labels": ["Wind", "Solar"],
                        "values": [94, 72],
                        "unit": "GWh",
                    },
                },
            ],
        }

    def test_native_objects_notes_and_counts(self):
        payload = export_pptx(self.model())
        with ZipFile(BytesIO(payload)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertTrue(
                any(
                    path.startswith("ppt/embeddings/") and path.endswith(".xlsx")
                    for path in archive.namelist()
                )
            )
        deck = Presentation(BytesIO(payload))
        self.assertEqual(len(deck.slides), 4)
        self.assertAlmostEqual(deck.slide_width / deck.slide_height, 16 / 9, places=5)
        self.assertEqual(deck.slides[0].shapes.title.text, "Renewable energy")
        generation = deck.slides[1]
        text = [shape.text for shape in generation.shapes if shape.has_text_frame]
        self.assertIn("Solar supplied 72 GWh.", text)
        self.assertIn("Source · Energy report, page 4", text)
        self.assertIn(
            "Energy report, page 4", generation.notes_slide.notes_text_frame.text
        )
        self.assertIn(
            "Review the reporting period.", generation.notes_slide.notes_text_frame.text
        )
        self.assertTrue(
            any(shape._element.xpath(".//a:buChar") for shape in generation.shapes)
        )
        table = next(shape.table for shape in deck.slides[2].shapes if shape.has_table)
        self.assertEqual(table.cell(1, 1).text, "Solar supplied 72 GWh.")
        chart = next(shape.chart for shape in deck.slides[3].shapes if shape.has_chart)
        self.assertEqual(chart.series[0].values, (94.0, 72.0))
        self.assertEqual(chart.series[0].name, "GWh")

    def test_theme_backgrounds_differ(self):
        colors = set()
        for theme in ("Professional", "modern_dark", "Minimal Light"):
            model = self.model()
            model["theme"] = theme
            slides = Presentation(BytesIO(export_pptx(model))).slides
            colors.add(str(slides[1].background.fill.fore_color.rgb))
        self.assertEqual(len(colors), 3)

    def test_dense_edits_keep_the_last_item(self):
        model = self.model()
        model["slides"] = [model["slides"][1]]
        model["slides"][0]["content"] = [f"Observation {i}." for i in range(34)]
        slides = Presentation(BytesIO(export_pptx(model))).slides
        self.assertGreater(len(slides), 1)
        self.assertIn("continued", slides[-1].shapes.title.text)
        bodies = [
            s.text for slide in slides for s in slide.shapes if s.name == "Content"
        ]
        self.assertIn("Observation 33.", "\n".join(bodies))

    def test_formula_like_labels_remain_literal_in_chart_workbook(self):
        model = self.model()
        model["slides"][-1]["chart"]["labels"][0] = "=1+1"
        with ZipFile(BytesIO(export_pptx(model))) as archive:
            workbook = archive.read(
                next(path for path in archive.namelist() if path.endswith(".xlsx"))
            )
        with ZipFile(BytesIO(workbook)) as embedded:
            self.assertNotIn(b"<f>", embedded.read("xl/worksheets/sheet1.xml"))

    def test_invalid_chart_rejected(self):
        model = self.model()
        model["slides"][-1]["chart"]["values"] = [23]
        with self.assertRaisesRegex(ValueError, "matching labels"):
            export_pptx(model)
