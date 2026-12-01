# Six-step CryptoGuard AI demo

Rehearse with the password model trained (`ai/models/password_model.joblib`). Launch the app (`python main.py`), which opens on **Dashboard**, then click **Scan Text & PII** (or **Smart Scan** in the sidebar). All values below are synthetic examples.

1. Paste the text below and click **Analyze**. Expect a High risk badge, a credit card finding, and a password disclosure finding.

   ```text
   Hi Ahmed, my card is 4539 1488 0343 6467 and the portal password: Sunshine123
   ```

2. Choose **Store**. The recommendation is **AES-256-GCM**. Click **Apply Recommendation** and show the prefilled **AES** screen (and verify **Dashboard** recorded the scan).
3. Type `123456` and show the amber Weak warning and `"Use this password anyway"` checkbox. Replace it with `Nile-Coffee-Train-92!` and show Strong. Enter the same passphrase in the confirmation field.
4. Click **Encrypt** and point to the green result. Click **Copy**, then **Clear**. Paste the Base64 token in the input, enter the same passphrase and click **Decrypt**. The green result and recovered text show that the package round-tripped.
5. Change one letter or digit near the middle of the Base64 token in the input. Click **Decrypt** again. The red bar says “Decryption failed: wrong key or the data was modified” and the output is empty.
6. In **RSA** (`RSA-2048`), click **Generate key pair** (note that the Private key PEM is masked by default; toggle **Show** or export if needed). Open **Signatures** in the sidebar (`Hash / Sign` in `Signature` mode), enter `Demo message`, and sign with the private PEM. Keep the signature, replace the PEM with the public key, paste the signature into the expected field, and click **Verify** (expect green). Change the text to `Demo messagE` and verify again (expect red).
