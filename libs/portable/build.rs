fn main() {
    // Both files live outside this package, so Cargo's default "rerun when any file
    // in the package changed" heuristic does not cover them. Without these lines a
    // cached target/ keeps the previously compiled resource, and a new res/icon.ico
    // never reaches the packer executable.
    println!("cargo:rerun-if-changed=../../res/icon.ico");
    println!("cargo:rerun-if-changed=../../res/manifest.xml");
    println!("cargo:rerun-if-changed=build.rs");

    #[cfg(windows)]
    {
        use std::io::Write;
        let mut res = winres::WindowsResource::new();
        res.set_icon("../../res/icon.ico")
            .set_language(winapi::um::winnt::MAKELANGID(
                winapi::um::winnt::LANG_ENGLISH,
                winapi::um::winnt::SUBLANG_ENGLISH_US,
            ))
            .set_manifest_file("../../res/manifest.xml");
        match res.compile() {
            Err(e) => {
                write!(std::io::stderr(), "{}", e).unwrap();
                std::process::exit(1);
            }
            Ok(_) => {}
        }
    }
}
