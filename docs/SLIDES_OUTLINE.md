# CryptoGuard AI slide outline

## 1. Protect local text and files

- Desktop course project
- Scan for sensitive content
- Choose a crypto action by intent
- Work offline

**Speaker notes**  
Start with a message containing payment data. Explain that the app helps the user decide how to protect it.

## 2. Where the work runs

- Tabs collect the inputs
- Controller validates and returns a result
- Crypto and AI modules do the work
- Queue brings worker results to Tkinter

**Speaker notes**  
Trace the Encrypt click through the controller and back to the colored status bar.

## 3. Learn with classical ciphers

- Caesar shifts each letter
- Vigenere repeats a letter key
- Both keep case and punctuation
- Break it ranks 25 Caesar shifts

**Speaker notes**  
Show how modular wraparound preserves the alphabet. Explain why the short key space is easy to search and why these ciphers are teaching tools.

## 4. AES-GCM and passwords

- PBKDF2-HMAC-SHA256 with 600,000 rounds
- Fresh 16-byte salt and 12-byte nonce
- GCM checks the authentication tag
- Uniform decryption failure

**Speaker notes**  
Point out where the salt and nonce live in the package. The password derives the key, and AES-GCM releases plaintext only after authentication succeeds.

## 5. RSA for a recipient

- 2048-bit RSA
- Recipient shares the public key
- OAEP wraps a random AES key
- Direct RSA tops out at 190 bytes

**Speaker notes**  
Explain how the recipient's private key recovers the AES key. Use the file workflow to show why RSA and AES are combined.

## 6. Verify integrity and origin

- SHA-256 fingerprint for accidental changes
- HMAC tag with a shared secret
- RSA-PSS signature with a private key
- Match or mismatch result

**Speaker notes**  
Invite the audience to compare what information is needed for each check. A trusted expected value is essential for a plain hash.

## 7. Smart Scan and recommendations

- Luhn and ID rules
- Credential and contact patterns
- Arabic digit highlights preserve offsets
- Store, Send and Verify select different actions

**Speaker notes**  
Show how the findings explain the level. A Low result records the current detector's evidence only.

## 8. Password strength model

- Synthetic training examples
- Labels and comparison from zxcvbn
- Random Forest selected by validation macro-F1
- Held-out macro-F1 of 0.9282
- Under 8 characters is always Weak

**Speaker notes**  
Explain that agreement with the label generator is limited evidence. The proposed hand-label accuracy was 0.6667, and the labels still need to be reviewed.

## 9. Tests and remaining checks

- 49 pytest tests passed
- Weak and Strong checks passed in the fixed demo
- Tamper, wrong-key and size cases
- Manual checklist for the desktop

**Speaker notes**  
Show the test matrix and distinguish requirement IDs from the full number of test methods. T28 still needs a manual run.

## 10. Performance from one run

- Median of 10 attempts
- PBKDF2 alone took 262.571 ms
- 1 MB AES round trip took 500.709 ms
- 1 MB hybrid RSA round trip took 32.387 ms

**Speaker notes**  
Use [the chart](benchmark_chart.png). Explain that the AES row includes deriving a password key twice, while hybrid RSA uses a random key. The table records the machine and Python version.

## 11. Live demo

- Scan the example and apply Store
- Show Weak and Strong
- Round-trip AES and edit Base64
- Verify a signature, then edit the message

**Speaker notes**  
Follow the [fixed script](DEMO_SCRIPT.md). Rehearse the Strong step after training and point to the empty output when the altered token is rejected.
