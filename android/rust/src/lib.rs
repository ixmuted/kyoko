pub mod config;
pub mod engine;
pub mod search;
pub mod security;
pub mod torrent;
pub mod uniffi_api;
pub(crate) mod uniffi_helpers;
pub mod util;

pub use uniffi_api::*;

uniffi::setup_scaffolding!();

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_kyoko_app_engine_AndroidTlsInit_nativeInit<'local>(
    mut env: jni::EnvUnowned<'local>,
    _class: jni::objects::JClass<'local>,
    context: jni::objects::JObject<'local>,
) {
    let outcome = env.with_env(|env| -> Result<(), jni::errors::Error> {
        let _ = rustls_platform_verifier::android::init_with_env(env, context)?;
        Ok(())
    });
    match outcome.into_outcome() {
        jni::Outcome::Ok(()) => {}
        jni::Outcome::Err(e) => {
            log::warn!("AndroidTlsInit failed: {e}");
        }
        jni::Outcome::Panic(_) => {
            log::warn!("AndroidTlsInit panicked during TLS verifier initialization");
        }
    }
}
