// SPDX-License-Identifier: MIT
//! No crates or C++ compiler required by the caller.
use std::{ffi::{c_char, c_int, c_void, CString}, ptr, slice};

#[repr(C)]
struct Vec3 { x: f32, y: f32, z: f32 }
#[repr(C)]
struct Sphere { center: Vec3, radius: f32 }

#[link(name = "stitch_native")]
unsafe extern "C" {
    fn st_open(path: *const c_char) -> *mut c_void;
    fn st_free(c: *mut c_void);
    fn st_count(c: *const c_void) -> c_int;
    fn st_positions(c: *const c_void) -> *const Vec3;
    fn st_link_count(c: *const c_void) -> c_int;
    fn st_buttons(c: *mut c_void) -> *mut f32;
    fn st_step(c: *mut c_void, dt: f32, zip: f32, g: *const Vec3,
               spheres: *const Sphere, count: c_int) -> c_int;
}

struct Cloth(*mut c_void);
impl Drop for Cloth {
    fn drop(&mut self) { unsafe { st_free(self.0) } }
}
impl Cloth {
    fn positions(&self) -> &[Vec3] {
        unsafe { slice::from_raw_parts(st_positions(self.0), st_count(self.0) as usize) }
    }
    fn step(&mut self, w: f32) {
        unsafe {
            let n = st_link_count(self.0) as usize;
            slice::from_raw_parts_mut(st_buttons(self.0), n).fill(w);
            assert_eq!(st_step(self.0, 1.0/60.0, w, ptr::null(), ptr::null(), 0), 1);
        }
    }
}

fn main() {
    let file = CString::new(std::env::args().nth(1).expect("pass a .stc path")).unwrap();
    let handle = unsafe { st_open(file.as_ptr()) };
    assert!(!handle.is_null(), "unable to load garment");
    let mut cloth = Cloth(handle);
    for frame in 0..120 {
        cloth.step(frame as f32/119.0);
        assert!(cloth.positions().iter().all(|v| (v.x+v.y+v.z).is_finite()));
    }
    println!("120 frames, {} vertices", cloth.positions().len());
}
