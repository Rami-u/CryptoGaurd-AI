# T28 desktop checklist

Open the app with `python main.py` after installing the requirements. Use disposable demo inputs and keys. Tick each item after checking it on a desktop.

- [ ] **Startup** opens Smart Scan and shows an amber notice when the password model is missing. Crypto operations are still available.
- [ ] **Layout** holds when resized down to 1000 × 700 and back up. Find output and controls on every tab.
- [ ] **Result bar** shows an icon, text and the correct color for success, warning and failure.
- [ ] **Input validation** gives a clear red message for an empty scan, a Caesar shift of `abc`, an invalid PEM and a file above 50 MB.
- [ ] **Smart Scan** loads UTF-8 text, highlights a spaced card number and Arabic digits at the correct offsets, and lists generic findings. Apply fills the recommended tab.
- [ ] **Smart Scan Verify** maps Accidental change, Tampering and Prove author to SHA-256, HMAC and Signature in Hash / Sign.
- [ ] **Classical** encrypts and decrypts both test vectors. Break it lists 25 Caesar shifts and disappears for Vigenere.
- [ ] **AES password** stays masked by default. Show switches visibility. Weak requires acknowledgment, and Encrypt stays disabled until the confirmation matches.
- [ ] **AES text** round-trips Arabic and emoji. Wrong password and a modified Base64 package show the same failure, with an empty output.
- [ ] **AES file** encrypts and decrypts a local binary file. Save both outputs and compare the recovered file with the original.
- [ ] **RSA** generates and exports both PEM keys. Load the public key to encrypt and the private key to decrypt. A different private key produces a red failure result.
- [ ] **RSA direct** accepts 190 bytes and gives a size message for 191 bytes.
- [ ] **Hash / Sign** computes SHA-256, HMAC and RSA-PSS. Verify a matching value, then verify after changing the input and see a red mismatch.
- [ ] **Background work** animates the progress indicator and disables the action during RSA key generation and file encryption. The window keeps responding.
- [ ] **Output controls** Copy and Save the result, Load related input, and Clear the original AES text and password.
- [ ] **Fixed demo** follows all six steps in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

Tester and date _______________________
