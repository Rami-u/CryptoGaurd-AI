# Six-step CryptoGuard AI demo

Rehearse with the password model trained and the app open on **Smart Scan**. All values below are synthetic examples.

1. Paste the text below and click **Analyze**. Expect a High badge, a card finding and a password disclosure finding.

   ```text
   Hi Ahmed, my card is 4539 1488 0343 6467 and the portal password: Sunshine123
   ```

2. Choose **Store**. The recommendation is AES-256-GCM. Click **Apply** and show the prefilled AES text.
3. Type `123456` and show the amber Weak warning and confirmation checkbox. Replace it with `Nile-Coffee-Train-92!` and show Strong. Enter the same passphrase in the confirmation field.
4. Click **Encrypt** and point to the green result. Click **Copy**, then **Clear**. Paste the Base64 token in the input, enter the same passphrase and click **Decrypt**. The green result and recovered text show that the package round-tripped.
5. Change one letter or digit near the middle of the Base64 token in the input. Click **Decrypt** again. The red bar says “Decryption failed: wrong key or the data was modified” and the output is empty.
6. Generate a demo RSA pair in **RSA**. In **Hash / Sign**, choose **Signature** and enter `Demo message`. Sign with the private PEM. Keep the signature, replace the PEM with the public key, paste the signature into the expected field and verify. Expect green. Change the text to `Demo messagE` and verify again. Expect red.
