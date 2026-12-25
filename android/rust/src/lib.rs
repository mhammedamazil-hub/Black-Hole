use jni::objects::{JClass, JString};
use jni::sys::jstring;
use jni::JNIEnv;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;

pub const SENSOR_WIDTH: f64 = 36.0;
pub const FORMAT: &str = "gargantua-camera-v1";
pub const MIN_DURATION: f64 = 1.0;
pub const MAX_DURATION: f64 = 60.0;
pub const MAX_FPS: u32 = 240;

/// Editable camera values. Distance and horizontal FOV map exactly to the
/// zip's frame_width/focal_mm arguments in lighting.setup_camera.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
pub struct Camera {
    pub azimuth: f64,
    pub elevation: f64,
    pub distance: f64,
    pub field_of_view: f64,
    pub roll: f64,
    pub center: [f64; 2],
}

impl Camera {
    pub fn focal_mm(&self) -> f64 {
        (SENSOR_WIDTH / 2.0) / (self.field_of_view.to_radians() / 2.0).tan()
    }

    pub fn frame_width(&self) -> f64 {
        self.distance * SENSOR_WIDTH / self.focal_mm()
    }
}

#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
pub struct CameraKeyframe {
    pub t: f64,
    pub camera: Camera,
}

#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
pub struct SegmentEase {
    pub index: usize,
    pub bezier: [f64; 4],
}

#[derive(Debug, Deserialize, Serialize)]
pub struct CameraProject {
    pub format: String,
    pub fps: u32,
    pub duration: f64,
    pub sensor_width: f64,
    pub keyframes: Vec<CameraKeyframe>,
    pub segments: Vec<SegmentEase>,
}

fn finite_camera(camera: &Camera) -> bool {
    [camera.azimuth, camera.elevation, camera.distance, camera.field_of_view, camera.roll]
        .iter()
        .all(|value| value.is_finite())
        && camera.center.iter().all(|value| value.is_finite())
}

/// Validate the exchange format before anything is sent to Blender/Colab.
pub fn validate(project: &CameraProject) -> Result<(), String> {
    if project.format != FORMAT {
        return Err("unsupported camera project format".into());
    }
    if project.fps == 0 || project.fps > MAX_FPS {
        return Err(format!("fps must be between 1 and {MAX_FPS}"));
    }
    if !project.duration.is_finite()
        || project.duration < MIN_DURATION
        || project.duration > MAX_DURATION
    {
        return Err(format!(
            "duration must be between {MIN_DURATION} and {MAX_DURATION} seconds"
        ));
    }
    if (project.sensor_width - SENSOR_WIDTH).abs() > 1e-6 {
        return Err("this project uses the zip 36 mm sensor".into());
    }
    if project.keyframes.len() < 2 {
        return Err("at least two camera keyframes are required".into());
    }
    if project.segments.len() + 1 != project.keyframes.len() {
        return Err("each keyframe interval must have exactly one easing curve".into());
    }
    for (index, key) in project.keyframes.iter().enumerate() {
        if !key.t.is_finite() || key.t < 0.0 || key.t > project.duration {
            return Err(format!("keyframe {} is outside the clip", index));
        }
        if index > 0 && key.t <= project.keyframes[index - 1].t {
            return Err("keyframe times must be strictly increasing".into());
        }
        let camera = &key.camera;
        if !finite_camera(camera)
            || camera.distance <= 0.0
            || camera.field_of_view <= 0.0
            || camera.field_of_view >= 180.0
            || !(-90.0..=90.0).contains(&camera.elevation)
        {
            return Err(format!("keyframe {} has invalid camera values", index));
        }
    }
    for (index, segment) in project.segments.iter().enumerate() {
        if segment.index != index {
            return Err("segment indices must be sequential".into());
        }
        let b = segment.bezier;
        if b.iter().any(|value| !value.is_finite())
            || !(0.0..=1.0).contains(&b[0])
            || !(0.0..=1.0).contains(&b[2])
            || !(-1.5..=1.5).contains(&b[1])
            || !(-1.5..=1.5).contains(&b[3])
        {
            return Err(format!("segment {} has an invalid easing curve", index));
        }
    }
    Ok(())
}

/// Validate and write the JSON shared with the Colab rendering notebook.
pub fn export_camera(json: &str, directory: &str) -> Result<String, String> {
    let project: CameraProject = serde_json::from_str(json)
        .map_err(|error| format!("invalid camera JSON: {error}"))?;
    validate(&project)?;
    fs::create_dir_all(directory).map_err(|error| error.to_string())?;
    let path = PathBuf::from(directory).join("camera-project.json");
    let encoded = serde_json::to_string_pretty(&project).map_err(|error| error.to_string())?;
    fs::write(&path, encoded).map_err(|error| error.to_string())?;
    Ok(path.to_string_lossy().into_owned())
}

fn cubic_bezier(x1: f64, y1: f64, x2: f64, y2: f64, x: f64) -> f64 {
    if x <= 0.0 {
        return 0.0;
    }
    if x >= 1.0 {
        return 1.0;
    }
    let coordinate = |t: f64, a: f64, b: f64| {
        let a1 = 1.0 - 3.0 * b + 3.0 * a;
        let b1 = 3.0 * b - 6.0 * a;
        let c1 = 3.0 * a;
        ((a1 * t + b1) * t + c1) * t
    };
    let slope = |t: f64, a: f64, b: f64| {
        let a1 = 1.0 - 3.0 * b + 3.0 * a;
        let b1 = 3.0 * b - 6.0 * a;
        let c1 = 3.0 * a;
        3.0 * a1 * t * t + 2.0 * b1 * t + c1
    };
    let mut t = x;
    for _ in 0..8 {
        let error = coordinate(t, x1, x2) - x;
        if error.abs() < 1e-6 {
            break;
        }
        let derivative = slope(t, x1, x2);
        if derivative.abs() < 1e-6 {
            break;
        }
        t = (t - error / derivative).clamp(0.0, 1.0);
    }
    if (coordinate(t, x1, x2) - x).abs() > 1e-4 {
        let (mut low, mut high) = (0.0, 1.0);
        for _ in 0..28 {
            t = (low + high) / 2.0;
            if coordinate(t, x1, x2) < x {
                low = t;
            } else {
                high = t;
            }
        }
    }
    coordinate(t, y1, y2)
}

fn mix(a: f64, b: f64, amount: f64) -> f64 {
    a + (b - a) * amount
}

/// Sample the same camera channels used by the Android editor and Colab export.
pub fn sample_camera(project: &CameraProject, time: f64) -> Camera {
    let keys = &project.keyframes;
    if time <= keys[0].t {
        return keys[0].camera.clone();
    }
    if time >= keys[keys.len() - 1].t {
        return keys[keys.len() - 1].camera.clone();
    }
    let mut index = 0;
    while index + 1 < keys.len() - 1 && keys[index + 1].t <= time {
        index += 1;
    }
    let left = &keys[index];
    let right = &keys[index + 1];
    let linear = ((time - left.t) / (right.t - left.t).max(1e-6)).clamp(0.0, 1.0);
    let ease = project.segments[index].bezier;
    let amount = cubic_bezier(ease[0], ease[1], ease[2], ease[3], linear);
    Camera {
        azimuth: mix(left.camera.azimuth, right.camera.azimuth, amount),
        elevation: mix(left.camera.elevation, right.camera.elevation, amount),
        distance: mix(left.camera.distance, right.camera.distance, amount),
        field_of_view: mix(left.camera.field_of_view, right.camera.field_of_view, amount),
        roll: mix(left.camera.roll, right.camera.roll, amount),
        center: [
            mix(left.camera.center[0], right.camera.center[0], amount),
            mix(left.camera.center[1], right.camera.center[1], amount),
        ],
    }
}

#[no_mangle]
pub extern "system" fn Java_com_example_realone_Rust_exportCamera(
    mut env: JNIEnv,
    _class: JClass,
    json: JString,
    directory: JString,
) -> jstring {
    let result = (|| -> Result<String, String> {
        let json: String = env
            .get_string(&json)
            .map_err(|error| error.to_string())?
            .into();
        let directory: String = env
            .get_string(&directory)
            .map_err(|error| error.to_string())?
            .into();
        export_camera(&json, &directory)
    })();
    match result {
        Ok(path) => env.new_string(path).unwrap().into_raw(),
        Err(message) => env
            .new_string(format!("ERROR: {message}"))
            .unwrap()
            .into_raw(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn camera(distance: f64) -> Camera {
        Camera {
            azimuth: 0.0,
            elevation: 3.0,
            distance,
            field_of_view: 6.867260724901044,
            roll: 11.7,
            center: [0.228, 0.008],
        }
    }

    fn project() -> CameraProject {
        CameraProject {
            format: FORMAT.into(),
            fps: 24,
            duration: 5.0,
            sensor_width: SENSOR_WIDTH,
            keyframes: vec![
                CameraKeyframe {
                    t: 0.0,
                    camera: camera(104.58333333333333),
                },
                CameraKeyframe {
                    t: 5.0,
                    camera: camera(101.66666666666667),
                },
            ],
            segments: vec![SegmentEase {
                index: 0,
                bezier: [0.0, 0.0, 1.0, 1.0],
            }],
        }
    }

    #[test]
    fn validates_and_samples_linear_camera() {
        let project = project();
        validate(&project).unwrap();
        let middle = sample_camera(&project, 2.5);
        assert!((middle.distance - 103.125).abs() < 1e-8);
        assert!((middle.frame_width() - 12.375).abs() < 1e-8);
    }

    #[test]
    fn distance_and_fov_map_to_zip_lens() {
        let camera = camera(104.58333333333333);
        assert!((camera.focal_mm() - 300.0).abs() < 1e-8);
        assert!((camera.frame_width() - 12.55).abs() < 1e-8);
    }

    #[test]
    fn supports_custom_duration_and_fps() {
        let mut project = project();
        project.duration = 60.0;
        project.fps = 60;
        project.keyframes[1].t = 60.0;
        validate(&project).unwrap();
        assert!((sample_camera(&project, 30.0).distance - 103.125).abs() < 1e-5);
        project.duration = 61.0;
        assert!(validate(&project).is_err());
        project.duration = 60.0;
        project.fps = 241;
        assert!(validate(&project).is_err());
    }

    #[test]
    fn rejects_missing_segment_curves() {
        let mut project = project();
        project.segments.clear();
        assert!(validate(&project).is_err());
    }

    #[test]
    fn rejects_non_finite_camera_values() {
        let mut project = project();
        project.keyframes[0].camera.distance = f64::NAN;
        assert!(validate(&project).is_err());
    }
}
