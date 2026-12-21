use qrcodegen::{QrCode, QrCodeEcc};

#[derive(Debug, Clone, uniffi::Record)]
pub struct QrMatrix {
    pub size: u32,
    pub modules: Vec<bool>,
}

pub fn generate_qr_matrix(text: &str) -> anyhow::Result<QrMatrix> {
    let qr = QrCode::encode_text(text.trim(), QrCodeEcc::Medium)
        .map_err(|e| anyhow::anyhow!("QR encode failed: {e:?}"))?;
    let size = qr.size() as i32;
    let mut modules = Vec::with_capacity((size * size) as usize);
    for y in 0..size {
        for x in 0..size {
            modules.push(qr.get_module(x, y));
        }
    }
    Ok(QrMatrix {
        size: size as u32,
        modules,
    })
}
