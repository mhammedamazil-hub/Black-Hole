import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from camera_project import default_project
from render_camera import encode_frames, parse_frames, parse_resolution


class RenderCameraTests(unittest.TestCase):
    def test_custom_frame_list_and_resolution(self):
        self.assertEqual(parse_frames('1,3-4', 4), [1, 3, 4])
        self.assertEqual(parse_frames('', 3), [1, 2, 3])
        self.assertEqual(parse_resolution('640x360'), (640, 360))
        for value in ('640', '640x361', '15x16', 'not-a-resolution'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_resolution(value)
        with self.assertRaises(ValueError):
            parse_frames('5', 4)

    def test_raw_encoder_uses_and_verifies_custom_timing(self):
        project = default_project(duration=1.5, fps=2)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frames = root / 'frames'
            frames.mkdir()
            for frame in range(1, 4):
                (frames / f'f_{frame:04d}.png').write_bytes(b'png')
            output = root / 'custom.mp4'
            probe_result = json.dumps({'streams': [{
                'nb_read_frames': '3', 'avg_frame_rate': '2/1',
                'pix_fmt': 'yuv420p', 'duration': '1.5',
            }]})
            with patch('render_camera.subprocess.run') as run, \
                    patch('render_camera.subprocess.check_output', return_value=probe_result) as probe:
                encode_frames(frames, output, project)
            command = run.call_args.args[0]
            self.assertEqual(command[command.index('-framerate') + 1], '2')
            self.assertEqual(command[command.index('-frames:v') + 1], '3')
            self.assertIn('-an', command)
            self.assertEqual(run.call_args.kwargs, {'check': True})
            self.assertEqual(probe.call_args.args[0][-1], str(output))

    def test_raw_encoder_rejects_missing_frames(self):
        project = default_project(duration=1.5, fps=2)
        with tempfile.TemporaryDirectory() as directory, \
                patch('render_camera.subprocess.run') as run:
            with self.assertRaises(FileNotFoundError):
                encode_frames(Path(directory), Path(directory) / 'out.mp4', project)
            run.assert_not_called()

    def test_raw_encoder_rejects_wrong_probe_timing(self):
        project = default_project(duration=1.5, fps=2)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frames = root / 'frames'
            frames.mkdir()
            for frame in range(1, 4):
                (frames / f'f_{frame:04d}.png').write_bytes(b'png')
            probe_result = json.dumps({'streams': [{
                'nb_read_frames': '2', 'avg_frame_rate': '2/1',
                'pix_fmt': 'yuv420p', 'duration': '1.0',
            }]})
            with patch('render_camera.subprocess.run'), \
                    patch('render_camera.subprocess.check_output', return_value=probe_result):
                with self.assertRaises(RuntimeError):
                    encode_frames(frames, root / 'bad.mp4', project)


if __name__ == '__main__':
    unittest.main()
