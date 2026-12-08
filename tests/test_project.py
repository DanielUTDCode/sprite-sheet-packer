import importlib.util
from pathlib import Path
import tempfile
import unittest
from PIL import Image

spec = importlib.util.spec_from_file_location('project', Path(__file__).resolve().parents[1] / 'src/project.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PackingTests(unittest.TestCase):
    def setUp(self):
        self.frames = [(Path('frame_1.png'), Image.new('RGBA', (3, 5), (10, 20, 30, 128))),
                       (Path('frame_2.png'), Image.new('RGBA', (5, 3), (60, 70, 80, 255))),
                       (Path('frame_3.png'), Image.new('RGBA', (1, 1), (90, 100, 110, 64)))]

    def test_natural_order(self):
        self.assertEqual(sorted(['frame_10.png', 'frame_2.png', 'frame_1.png'], key=p.natural_key),
                         ['frame_1.png', 'frame_2.png', 'frame_10.png'])

    def test_centering_padding_and_incomplete_row(self):
        sheet, data = p.build_sheet(self.frames, 2, 1)
        self.assertEqual(sheet.size, (14, 14))
        self.assertEqual([(r['x'], r['y']) for r in data['frames']], [(2, 1), (8, 2), (3, 10)])
        self.assertEqual(sheet.getpixel((13, 13)), (0, 0, 0, 0))

    def test_pixels_survive_export(self):
        sheet, data = p.build_sheet(self.frames, 2, 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sheet.png'
            sheet.save(path)
            with Image.open(path) as exported:
                for (_, original), r in zip(self.frames, data['frames']):
                    crop = exported.crop((r['x'], r['y'], r['x'] + original.width, r['y'] + original.height))
                    self.assertEqual(crop.tobytes(), original.tobytes())

    def test_reordering(self):
        sheet, data = p.build_sheet(self.frames[::-1], 1, 0)
        self.assertEqual(data['frames'][0]['name'], 'frame_3.png')
        self.assertEqual(sheet.getpixel((2, 2)), (90, 100, 110, 64))

    def test_invalid_layout(self):
        for columns, padding in [(0, 0), (257, 0), (1, -1), (1, 65)]:
            with self.subTest(columns=columns, padding=padding), self.assertRaises(ValueError):
                p.build_sheet(self.frames, columns, padding)
        with self.assertRaises(ValueError):
            p.build_sheet([], 1, 0)

    def test_output_size_limit(self):
        with self.assertRaises(ValueError):
            p.build_sheet([(Path('big.png'), Image.new('RGBA', (400, 400)))], 256, 0)

    def test_load_valid_invalid_and_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            valid = Path(folder) / 'frame.png'
            self.frames[0][1].save(valid)
            self.assertEqual(p.load_frames([valid])[0][1].tobytes(), self.frames[0][1].tobytes())
            invalid = Path(folder) / 'bad.png'
            invalid.write_text('invalid image')
            for paths in [[invalid], [], [valid] * 257]:
                with self.assertRaises(ValueError):
                    p.load_frames(paths)

    def test_preview_keeps_original(self):
        sheet, _ = p.build_sheet(self.frames, 2, 1)
        original = sheet.tobytes()
        for background in ['Checkerboard', '#ffffff', '#172538']:
            result = p.make_preview(sheet, 80, 60, background)
            self.assertEqual(result.mode, 'RGB')
            self.assertLessEqual(result.width, 80)
            self.assertLessEqual(result.height, 60)
        self.assertEqual(sheet.tobytes(), original)

    def test_sample(self):
        sample = Path(__file__).resolve().parents[1] / 'samples/bouncing_blob'
        frames = p.load_frames(sorted(sample.glob('*.png'), key=p.natural_key))
        sheet, _ = p.build_sheet(frames, 4, 2)
        self.assertEqual(len(frames), 8)
        self.assertEqual(sheet.size, (400, 200))


if __name__ == '__main__':
    unittest.main()
