import copy
import unittest

from camera_project import (
    camera_to_zip,
    cubic_bezier,
    default_project,
    frame_count,
    sample_camera,
    validate_project,
)


class CameraProjectTests(unittest.TestCase):
    def test_default_matches_zip_and_frame_count(self):
        project = default_project()
        self.assertTrue(validate_project(project))
        self.assertEqual(frame_count(project), 120)
        start = camera_to_zip(project['keyframes'][0]['camera'])
        end = camera_to_zip(project['keyframes'][1]['camera'])
        self.assertAlmostEqual(start['frame_width'], 12.55)
        self.assertAlmostEqual(start['focal'], 300.0)
        self.assertAlmostEqual(end['frame_width'], 12.2)
        self.assertAlmostEqual(sample_camera(project, 2.5)['distance'], 103.125, delta=1e-5)

    def test_linear_bezier_endpoints(self):
        self.assertEqual(cubic_bezier(0, 0, 1, 1, 0), 0)
        self.assertAlmostEqual(cubic_bezier(0, 0, 1, 1, 0.25), 0.25, places=6)
        self.assertEqual(cubic_bezier(0, 0, 1, 1, 1), 1)

    def test_segments_are_independent(self):
        project = default_project()
        project['keyframes'] = [
            {'t': 0, 'camera': copy.deepcopy(project['keyframes'][0]['camera'])},
            {'t': 2.5, 'camera': dict(copy.deepcopy(project['keyframes'][0]['camera']), azimuth=20)},
            {'t': 5, 'camera': dict(copy.deepcopy(project['keyframes'][0]['camera']), azimuth=40)},
        ]
        project['segments'] = [
            {'index': 0, 'bezier': [0, 0, 1, 1]},
            {'index': 1, 'bezier': [0.42, 0, 0.58, 1]},
        ]
        self.assertAlmostEqual(sample_camera(project, 1.25)['azimuth'], 10, delta=1e-5)
        self.assertLess(sample_camera(project, 3.0)['azimuth'], 24)
        project['segments'][1]['bezier'] = [0, 0, 1, 1]
        self.assertAlmostEqual(sample_camera(project, 3.0)['azimuth'], 24, delta=1e-5)
        self.assertAlmostEqual(sample_camera(project, 1.25)['azimuth'], 10, delta=1e-5)

    def test_custom_duration_and_fps(self):
        project = default_project(duration=60, fps=60)
        self.assertTrue(validate_project(project))
        self.assertEqual(frame_count(project), 3600)
        self.assertEqual(project['keyframes'][1]['t'], 60)
        self.assertAlmostEqual(sample_camera(project, 30)['distance'], 103.125, delta=1e-5)
        with self.assertRaises(ValueError):
            validate_project(default_project(duration=61, fps=60))
        with self.assertRaises(ValueError):
            validate_project(default_project(duration=5, fps=241))

    def test_missing_segment_is_rejected(self):
        project = default_project()
        project['segments'] = []
        with self.assertRaises(ValueError):
            validate_project(project)


if __name__ == '__main__':
    unittest.main()
