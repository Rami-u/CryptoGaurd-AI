# CryptoGuard AI: Project Specification

Nov 29, 2026 · @rami

## 1. Overview

CryptoGuard AI is an offline desktop application that encrypts, signs and hashes data, and uses machine-learning models to help the user choose safe settings. It is built for the course project "Cryptographic Algorithms and AI-Based Security Application" and meets its requirements: a GUI, several cryptographic algorithms and at least one working AI feature.

**Problem.** People protect data inconsistently. They do not know whether a text is sensitive, which algorithm fits their goal, or that a weak password undermines even AES-256. CryptoGuard AI answers those three questions inside the encryption workflow instead of leaving them to the user.

**Abstract.** CryptoGuard AI combines classical and modern cryptography with machine-learning decision support in one graphical interface. The cryptographic core implements the Caesar and Vigenère ciphers from scratch, AES-256-GCM authenticated encryption with PBKDF2 key derivation, RSA-OAEP encryption (including hybrid RSA and AES for large data), RSA-PSS digital signatures, and SHA-256 and HMAC for integrity checks. A Sensitive-Data Detector combines rule-based checks (regular expressions, Luhn validation, national-ID validation) with a TF-IDF and Logistic Regression classifier to assign a Low, Medium or High risk level. A Password Strength Model evaluates the password from which the AES key is derived and warns the user before encryption. A rule-based recommender maps the risk level and the user's intent to a suitable algorithm. The application is tested with successful and failing scenarios, including wrong keys, tampered ciphertext, modified messages and invalid inputs, and the models are evaluated with accuracy, precision, recall and confusion matrices.

| Item | Detail |
| --- | --- |
| Type | Desktop application, runs fully offline |
| Language and GUI | Python, CustomTkinter |
| Cryptography | Caesar, Vigenère, AES-256-GCM, RSA-2048 (OAEP and PSS), SHA-256, HMAC-SHA256 |
| AI features | Sensitive-Data Detector, Password Strength Model, rule-based Recommender |
| Team | 5 to 8 students |

**How to read this spec.** Sections 1 to 3 and 12 describe the project for the instructor. Sections 4 to 11 are the build guide: parameters, interfaces, GUI behavior and tests that each team member codes against.

## 2. Scope, goals and non-goals

The project delivers one offline desktop application with a complete cryptographic core and AI features that work in the live demo, and everything else is cut first if time runs short.

### Goals

1. Implement classical and modern encryption, hashing and public-key cryptography (Caesar, Vigenère, AES, RSA, SHA-256).
2. Provide a GUI where the user selects an algorithm and performs encryption, decryption, hashing, signing and verification.
3. Implement and demonstrate AI security features that change what the user does, not only describe it.
4. Test successful operations, invalid keys, modified messages and incorrect inputs, and measure correctness and performance.
5. Deliver a report and a presentation with a live demonstration.

### Priorities

| Priority | Items |
| --- | --- |
| Must | All crypto modules and their tests; five GUI tabs; Sensitive-Data Detector; Password Strength Model; test report; written report and slides |
| Should | Recommender; hybrid RSA for any data size; "Break it" for Caesar; saving and loading encrypted files; performance benchmarks |
| Could | Toy RSA demo (p = 61, q = 53); drag-and-drop files; dark mode |

If time runs short, cut Could items first, then Should items, then the Detector's ML layer (its rule layer stays). The Password Strength Model is never cut, because it is the minimum AI feature that satisfies the assignment.

### Non-goals

- No server, accounts, network calls or chat interface. The application never sends data off the machine.
- No Arabic-language detection or Arabic GUI in this version.
- No formal security audit, secure deletion or protection against malware on the user's machine.
- No streaming encryption of very large files. The file size limit is 50 MB.

## 3. Target users and use cases

The target user is anyone who handles sensitive data on their own computer without a cryptography background, plus students learning how the algorithms differ.

| Situation | When | What the application does |
| --- | --- | --- |
| Employee sends a file with customer data | Before attaching it to an email | Detects sensitive content and recommends encryption |
| Student keeps a note containing a login | When saving it on a laptop | Encrypts with AES-256-GCM and warns about a weak password |
| User downloads a program | After the download | Computes SHA-256 and compares it with the published hash |
| Manager must prove a contract is unchanged | At signing | Signs it with RSA-PSS so anyone can verify |
| Student studies cryptography | While revising | The Classical tab shows why Caesar and Vigenère are insecure |

### Why a desktop application

- Sensitive text such as card numbers and passwords must never leave the machine before it is encrypted. A web server would receive it in clear text, which defeats the purpose.
- There is no server to secure, no accounts, and no internet requirement for the demo.
- The assignment asks for a graphical user interface, not a website.

Commercial data-loss-prevention (DLP) tools do something similar for companies. CryptoGuard AI is a teaching prototype of that idea, not a replacement for audited tools such as VeraCrypt or GPG.

## 4. Functional requirements: cryptographic core

The cryptographic core is four modules with no GUI and no AI dependencies, so each can be built and tested alone. Classical ciphers are written from scratch to show understanding. Modern algorithms use the `cryptography` library and the Python standard library, and are never implemented by hand.

| Algorithm | Implementation | Parameters | Output |
| --- | --- | --- | --- |
| Caesar | From scratch | Integer shift 1 to 25 | Text |
| Vigenère | From scratch | Key of one or more letters | Text |
| AES-256-GCM | `cryptography` | Key from PBKDF2-HMAC-SHA256 with 600,000 iterations and a random 16-byte salt; random 12-byte nonce; 16-byte tag | Base64 of version (1 byte), salt, nonce, ciphertext and tag |
| RSA-OAEP | `cryptography` | 2048-bit key, e = 65537, OAEP with SHA-256 and MGF1-SHA-256 | Hybrid package (FR-9) |
| RSA-PSS | `cryptography` | SHA-256, MGF1-SHA-256, salt length 32 | Base64 signature |
| SHA-256 | `hashlib` | Files read in 64 KB chunks | 64 hex characters |
| HMAC-SHA256 | `hmac` | User secret as key; `compare_digest` for verification | 64 hex characters |

### Classical ciphers

- **FR-1** Caesar and Vigenère preserve letter case and leave non-letters unchanged. In Vigenère, non-letters do not advance the key position.
- **FR-2** Caesar accepts shifts 1 to 25. Vigenère accepts keys that contain only letters.
- **FR-3** "Break it" tries all 25 Caesar shifts and ranks the results by English letter-frequency score, best first.
- **FR-4** Test vectors: Caesar `HELLO` with shift 3 gives `KHOOR`. Vigenère `ATTACKATDAWN` with key `LEMON` gives `LXFOPVEFRNHR`.

### AES-256-GCM

- **FR-5** Every encryption generates a new salt and a new nonce, so encrypting the same text twice gives different output.
- **FR-6** Decryption recomputes the key from the stored salt and checks the authentication tag. A wrong password and a modified byte fail the same way and raise `DecryptionError`. No partial plaintext is ever returned.
- **FR-7** Text and files are both supported. The file size limit is 50 MB, and empty input is rejected.

### RSA

- **FR-8** The application generates 2048-bit key pairs and exports them as PEM. The private key can be protected with a passphrase.
- **FR-9** Encryption is hybrid. A random 256-bit AES key encrypts the data with AES-GCM, and RSA-OAEP encrypts only that key. The package is version (1 byte), wrapped key (256 bytes), nonce (12 bytes), then ciphertext and tag.
- **FR-10** A direct RSA mode exists only to demonstrate the size limit. With OAEP and SHA-256, a 2048-bit key encrypts at most 190 bytes, and longer input raises `InvalidInputError`.
- **FR-11** RSA-PSS signs with the private key and verifies with the public key. A changed message, a changed signature or the wrong public key makes verification return `False`.

### Hashing and HMAC

- **FR-12** SHA-256 hashes text or files and compares the result with an expected hash.
- **FR-13** HMAC-SHA256 hashes with a secret key. The application explains that a plain hash detects accidental change only, because an attacker who modifies a file can recompute its hash, while HMAC and signatures require a secret.

## 5. AI components

Two trained models and one rule-based recommender sit inside the workflow and change what the user does. The Detector decides whether to encrypt, the Recommender decides how, and the Password Strength Model checks the key material. All inference runs locally, and models load once at startup.

### 5.1 Sensitive-Data Detector

**Purpose.** Find sensitive content in text and assign a Low, Medium or High risk level with reasons.

**Layer 1: rules.** Precise patterns beat machine learning for structured data.

| Finding | Detection | Severity |
| --- | --- | --- |
| Credit card | 13 to 19 digits, spaces or dashes allowed, passes the Luhn check | High |
| Egyptian national ID | 14 digits, century digit 2 or 3, valid YYMMDD birth date, valid governorate code | High |
| Password disclosure | Keyword such as `password`, `pwd` or `passcode` followed by `:` or `=` and a value | High |
| Private key or API key | PEM private-key header; token patterns such as AWS access key IDs | High |
| Email address | Standard email pattern | Medium |
| Phone number | Egyptian mobile (010, 011, 012 or 015 plus 8 digits, optional +20) | Medium |

The Luhn check separates a card number from any other 16-digit number, such as an order ID. Example: `4539148803436467` passes, and changing its last digit to 8 fails.

**Layer 2: ML classifier.** Rules cannot read context such as "the server login is...". A TF-IDF vectorizer (word 1-grams and 2-grams) feeds a multinomial Logistic Regression that outputs a probability for Low, Medium and High.

- **Low:** no personal or credential information, such as meeting times or general chat.
- **Medium:** personal contact or identity details, such as a name with a phone number, an address or a birth date.
- **High:** credentials, payment data, government IDs, private keys and API keys.

**Fusion rule.** The final level is the higher of the rule level and the ML level. The ML result counts only when its top probability is at least 0.6 (configurable), and it can raise a level but never lower one set by a rule.

**Training data.** No public dataset is labeled by sensitivity level, so the team generates labeled sentences from templates with random names, numbers and phrases (Faker), about 1,000 per class. The report states plainly that the data is synthetic. To avoid inflated scores, train and test sets are split by template family, so a test sentence never shares a template with a training sentence.

**Evaluation.** Accuracy, per-class precision, recall and F1, and a confusion matrix on two sets: held-out synthetic templates, and at least 60 sentences (20 per class) hand-written by team members who did not write the templates. Targets, to be confirmed by measurement: macro-F1 of 0.90 on held-out templates and 0.80 on the hand-written set. Results are reported even if they miss the targets.

### 5.2 Password Strength Model

**Purpose.** Score the password that will protect the data, because an AES-256 key derived from a weak password can be guessed in seconds. The model rates it Weak, Medium or Strong as the user types.

- **Features:** length; counts of lowercase, uppercase, digits and symbols; number of character classes; Shannon entropy; character 1-grams to 3-grams; membership in a common-password list; repeated or sequential patterns.
- **Model:** Logistic Regression or Random Forest, whichever scores better on a validation split, trained on a public labeled password-strength dataset that the team picks and cites.
- **Rule override:** passwords shorter than 8 characters are always Weak.
- **Baseline:** the `zxcvbn` estimator, with scores 0 to 1 mapped to Weak, 2 to Medium and 3 to 4 to Strong. The report shows how often the model and the baseline agree.
- **Caveat:** many public datasets label passwords with a simple length and character-class rule, so a high score may only mean the model relearned that rule. The team also checks 30 hand-labeled passwords and the zxcvbn agreement, and says so in the report.
- **Behavior:** the GUI waits 200 ms after the last keystroke before scoring. Weak shows a warning and requires confirmation, Medium shows a note, and Strong shows nothing. The password is never logged, stored or sent anywhere.
- **Evaluation:** accuracy, per-class precision and recall, and a confusion matrix. Target: macro-F1 of 0.90 against the dataset labels.

### 5.3 Smart Crypto Recommender

The Recommender is rule-based decision logic driven by the Detector's output, not a separately trained model. It takes the risk level and what the user wants to do, and returns an algorithm, the tab to open, a plain-language reason and any warnings.

| Intent | Risk | Recommendation | Reason shown to the user |
| --- | --- | --- | --- |
| Store | Low | Encryption optional; AES-256-GCM if wanted | Nothing sensitive was found |
| Store | Medium or High | AES-256-GCM | The same person encrypts and decrypts, so one password is enough, and GCM detects tampering |
| Send | Low | Encryption optional | Nothing sensitive was found |
| Send | Medium or High | RSA-OAEP hybrid | No secret has to be shared in advance, and only the recipient's private key decrypts |
| Verify: accidental change | Any | SHA-256 | A fingerprint reveals accidental corruption or a bad download |
| Verify: tampering, shared secret | Any | HMAC-SHA256 | An attacker cannot recompute the tag without the secret |
| Verify: prove who sent it | Any | RSA-PSS signature | Only the private-key owner can sign, and anyone can verify |

For Send, AES with a password shared over a separate channel is offered as an alternative. High risk raises the bar on passwords: a Medium password also triggers a warning. Caesar and Vigenère are never recommended; they appear only in the Classical tab, labeled educational.

## 6. Architecture and project structure

The application has three layers with one-way dependencies: the GUI calls the controller, and the controller calls the crypto and AI modules. The GUI never contains cryptographic logic, so team members build and test modules in parallel and the interface can change without breaking the core.

&#91;embedded content: architecture · GUI, controller, crypto core, AI\]

Tabs call the controller, which runs slow work off the UI thread and calls the crypto and AI modules. The modules never call back up.

### Rules

- `crypto/` never imports from `ai/`, `services/` or `gui/`. `ai/` never imports from `gui/`.
- `services/controller.py` is the only module the GUI calls. It catches `CryptoError` and returns a result object (status, message, data) that tabs simply display.
- Anything slow runs in a worker thread so the window never freezes: PBKDF2 key derivation, key generation, file work and inference on long text.
- Models in `ai/models/` load once at startup. If a model file is missing, the application still starts, disables the AI features and shows a notice.

### Technology

| Component | Technology | Used for |
| --- | --- | --- |
| Language | Python 3.10 or newer | Everything |
| Cryptography | `cryptography`, `hashlib`, `hmac` | AES-GCM, RSA, PBKDF2, hashing, HMAC |
| Machine learning | scikit-learn, NumPy, joblib | Training, saving and loading both models |
| GUI | CustomTkinter | Tabs, controls, result bar |
| Data generation | Faker | Detector training sentences (training only) |
| Baseline | `zxcvbn` | Password model comparison (evaluation only) |
| Testing | pytest | One test file per module |

### Folder layout

```
cryptoguard/
├── main.py
├── crypto/
│   ├── classical.py        Caesar, Vigenère (from scratch)
│   ├── aes.py              AES-256-GCM and PBKDF2
│   ├── rsa.py              keys, OAEP, hybrid, PSS
│   ├── hashing.py          SHA-256, HMAC
│   └── errors.py           CryptoError and subclasses
├── ai/
│   ├── detector.py         rules, ML, fusion
│   ├── password_model.py
│   ├── recommender.py
│   └── models/             saved .joblib files
├── training/
│   ├── make_detector_data.py
│   ├── train_detector.py
│   └── train_password.py
├── services/
│   └── controller.py       runs work off the UI thread
├── gui/
│   ├── app.py
│   └── tabs/               smart_scan, classical, aes_tab, rsa_tab, hash_sign
├── data/                   generated sets and the hand-written test set
├── tests/                  one test_*.py per module
└── requirements.txt
```

## 7. Module interfaces

These signatures are frozen on day one, so every team member can code and test against them before the other modules exist. Implementations may add private helpers but must not change a public signature without agreement from the integration lead.

### Crypto modules

```python
# crypto/classical.py
def caesar_encrypt(text: str, shift: int) -> str
def caesar_decrypt(text: str, shift: int) -> str
def caesar_break(ciphertext: str) -> list[tuple[int, str, float]]  # (shift, plaintext, score), best first
def vigenere_encrypt(text: str, key: str) -> str
def vigenere_decrypt(text: str, key: str) -> str

# crypto/aes.py
def encrypt_text(plaintext: str, password: str) -> str            # Base64 package
def decrypt_text(token: str, password: str) -> str
def encrypt_bytes(data: bytes, password: str) -> bytes
def decrypt_bytes(blob: bytes, password: str) -> bytes

# crypto/rsa.py
def generate_keypair(bits: int = 2048, passphrase: str | None = None) -> tuple[bytes, bytes]  # (private_pem, public_pem)
def hybrid_encrypt(data: bytes, public_pem: bytes) -> bytes
def hybrid_decrypt(blob: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes
def rsa_encrypt_direct(data: bytes, public_pem: bytes) -> bytes    # at most 190 bytes
def rsa_decrypt_direct(blob: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes
def sign(data: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes
def verify(data: bytes, signature: bytes, public_pem: bytes) -> bool

# crypto/hashing.py
def sha256_hex(data: bytes) -> str
def sha256_file(path: str) -> str
def verify_sha256(data: bytes, expected_hex: str) -> bool
def hmac_sha256_hex(data: bytes, key: bytes) -> str
def hmac_verify(data: bytes, key: bytes, expected_hex: str) -> bool
```

### AI modules

```python
# ai/detector.py
@dataclass
class Finding:
    kind: str                 # "credit_card", "email", ...
    start: int
    end: int
    severity: str             # "low" | "medium" | "high"
    message: str

@dataclass
class RiskReport:
    level: str                # final fused level
    findings: list[Finding]
    ml_level: str | None
    ml_probabilities: dict[str, float]
    reasons: list[str]

def analyze(text: str) -> RiskReport

# ai/password_model.py
@dataclass
class StrengthResult:
    label: str                # "weak" | "medium" | "strong"
    score: float              # model probability of the label
    hints: list[str]

def assess(password: str) -> StrengthResult

# ai/recommender.py
@dataclass
class Recommendation:
    algorithm: str            # "aes-256-gcm" | "rsa-hybrid" | "sha-256" | "hmac-sha256" | "rsa-pss" | "none"
    tab: str                  # tab to open when the user clicks Apply
    rationale: str
    warnings: list[str]

def recommend(report: RiskReport, intent: str, goal: str | None = None) -> Recommendation
# intent: "store" | "send" | "verify"
# goal (verify only): "accidental" | "tampering" | "author"
```

### Errors

All modules raise subclasses of `CryptoError`. The controller turns each into a red result-bar message, and no exception ever reaches the user as a traceback.

| Error | Raised when | Message shown |
| --- | --- | --- |
| `InvalidInputError` | Empty input, shift outside 1 to 25, non-letter Vigenère key, direct RSA input over 190 bytes, file over 50 MB | Names the field and the rule, for example "Shift must be a number from 1 to 25" |
| `InvalidKeyError` | A PEM key cannot be parsed, or a private key is used where a public key is needed | "Invalid key" |
| `DecryptionError` | Wrong password, wrong private key, or modified or truncated data | "Decryption failed: wrong key or the data was modified" |

## 8. GUI specification

The GUI is a single CustomTkinter window with five tabs, one consistent result bar, and the same four buttons (Copy, Save, Load, Clear) wherever output appears. It is a form-based tool, not a chat: the user fills fields and presses buttons.

### Global behavior

- **Result bar** at the bottom of every tab: green for success, red for failure, amber for a warning. Each state also has an icon and a text message, so meaning never depends on color alone.
- **Responsiveness:** any operation that may take noticeable time shows a spinner and disables its button until it finishes.
- **Validation:** empty or invalid fields produce a clear message in the result bar and never an exception.
- **Window:** minimum size 1000 by 700 pixels; fields and output boxes grow with the window.
- **Next-steps line** under the output of Encrypt, Sign and Hash, with a sentence that depends on the intent (see section 9).

### Tabs

| Tab | Inputs | Actions | Output |
| --- | --- | --- | --- |
| Smart Scan | Text box or loaded .txt file; intent selector (Store, Send, Verify) | Analyze; Apply | Highlighted sensitive spans, findings list, risk badge, recommendation card |
| Classical | Text; Caesar or Vigenère; key | Encrypt; Decrypt; Break it (Caesar only) | Result text; ranked list of all 25 Caesar shifts; label "Educational only, not secure" |
| Symmetric (AES) | Text or file; password with show and hide; strength bar | Encrypt; Decrypt | Base64 package or recovered text |
| Asymmetric (RSA) | Text or file; public key or private key (paste or load PEM); optional passphrase | Generate key pair; Export keys; Encrypt; Decrypt | Hybrid package or recovered text; note explaining why RSA wraps an AES key |
| Hash / Sign | Text or file; mode selector (SHA-256, HMAC, Signature); key or secret; expected hash or signature | Compute; Verify; Sign | Hash, signature, and a match or mismatch result |

### Smart Scan details

- Analyze highlights each finding by severity and lists it in plain words, for example "Valid credit card number".
- The risk badge shows Low, Medium or High with the reasons behind it.
- The recommendation card shows the algorithm, the reason and any warnings. Apply opens the matching tab with the text and algorithm already filled in.

### AES tab details

- The strength bar updates as the user types and shows Weak, Medium or Strong.
- A Weak password shows an amber warning and a confirmation checkbox, "Use this password anyway". Encrypt stays disabled until the box is ticked.
- A confirm-password field must match before Encrypt is enabled.
- After encrypting, Clear empties the original text box so the clear text does not stay on screen.

## 9. User workflows

There are two ways in: the smart path starts in Smart Scan and is the main demo, and the manual path goes straight to an algorithm tab. Everything below happens on the user's own machine with no network.

### Smart path: protect sensitive text

1. **Start.** The application loads both models once and opens on Smart Scan.
2. **Input.** The user pastes text or loads a .txt file.
3. **Analyze.** The Detector runs its rules, then the ML classifier. The user sees highlighted spans, a findings list and a risk badge with reasons.
4. **Intent.** The user chooses Store, Send or Verify, because the right algorithm depends on the goal as well as the risk.
5. **Recommend.** The Recommender shows an algorithm, a reason and warnings. The user clicks Apply, and the matching tab opens with the text filled in.
6. **Password.** The user types the password that will protect the data and the strength bar updates.
   - Weak: amber warning, and Encrypt stays disabled until the user ticks "Use this password anyway".
   - Medium or Strong: no block.
7. **Encrypt.** The application derives the key, encrypts, and shows the Base64 package with a green result bar and a next-steps line. The user copies or saves it and clears the original text.
8. **Decrypt.** The user loads the package and enters a password.
   - Correct password, untouched data: the original text appears and the bar is green.
   - Wrong password or any modified byte: the bar is red with "Decryption failed: wrong key or the data was modified", and no text is shown.

### Send a message with RSA

1. The recipient generates a key pair in the RSA tab and shares the public key. The private key stays with them.
2. The sender pastes the message and the recipient's public key, then clicks Encrypt. The application encrypts with a random AES key and wraps that key with RSA-OAEP.
3. The recipient loads their private key (and passphrase if set) and clicks Decrypt. A wrong private key gives a red result.

### Check integrity

1. **Hash:** compute SHA-256 of a text or file, then Verify against an expected hash. The result is match (green) or mismatch (red).
2. **Sign:** the owner signs with the private key. Anyone with the public key verifies the message and signature, and a one-character change to the message fails verification.
3. **HMAC:** the same flow with a shared secret instead of a key pair.

### Learn with the Classical tab

1. The user picks Caesar or Vigenère, enters text and a key, and clicks Encrypt or Decrypt.
2. For Caesar, Break it lists all 25 shifts ranked by likelihood, which shows why 25 possible keys offer no security.

### Next-steps messages

| After | Message shown |
| --- | --- |
| AES encrypt (store) | Save the file, clear the original text and remember your password. It cannot be recovered. |
| AES encrypt (send) | Share the password through a different channel than the encrypted text. |
| RSA encrypt | Send only the encrypted output. The recipient decrypts with their private key. |
| Hash or Sign | Share the hash or signature through a separate trusted channel. |

### What the user sees when something goes wrong

| User action | Application response |
| --- | --- |
| Leaves a required field empty | Red bar, for example "Enter a key first" |
| Non-numeric Caesar shift | Red bar: "Shift must be a number from 1 to 25" |
| Invalid or mismatched RSA key | Red bar: "Invalid key" |
| Weak AES password | Amber warning and confirmation checkbox |
| Wrong password or modified data | Red bar: "Decryption failed: wrong key or the data was modified" |
| File over 50 MB | Red bar that names the limit |

### Fixed demo script

The presentation uses the same scenario every time, so it can be rehearsed and automated as test T27.

1. Paste: "Hi Ahmed, my card is 4539 1488 0343 6467 and the portal password: Sunshine123". Analyze shows a valid card number, a password disclosure and a HIGH badge.
2. Choose Store. The recommendation is AES-256-GCM. Click Apply.
3. Type `123456` and show the Weak warning. Replace it with `Nile-Coffee-Train-92!` and show Strong.
4. Encrypt (green), then Decrypt (green) to recover the original text.
5. Change one character in the middle of the Base64 text and Decrypt again. The bar turns red. This is the key moment of the demo.
6. In Hash / Sign, sign a message and verify it (green). Edit one character and verify again (red).

## 10. Testing and evaluation plan

Every module has its own pytest file, and each failure case must produce a specific, visible error rather than wrong output. Tests T01 to T27 are automated, T28 is a manual GUI checklist, and T29 is the benchmark.

### Test matrix

| ID | Module | Scenario | Expected result |
| --- | --- | --- | --- |
| T01 | Caesar | `HELLO` with shift 3 | `KHOOR`; decrypting returns `HELLO` |
| T02 | Caesar | Shift 0, 26, 3.5 or "abc" | `InvalidInputError` |
| T03 | Caesar | `Hi, 5!` | Case and non-letters preserved |
| T04 | Caesar | Break it on an English sentence of 50 or more characters | Correct shift ranked first |
| T05 | Vigenère | `ATTACKATDAWN` with key `LEMON` | `LXFOPVEFRNHR`; decrypting returns the original |
| T06 | Vigenère | Empty key, or a key containing digits | `InvalidInputError` |
| T07 | AES | Round trip with ASCII, Arabic and emoji text; empty text | Text recovered exactly; empty text raises `InvalidInputError` |
| T08 | AES | Wrong password | `DecryptionError` |
| T09 | AES | Flip one byte in the salt, nonce, ciphertext or tag | `DecryptionError` each time |
| T10 | AES | Same text and password encrypted twice | Two different outputs, both decrypt |
| T11 | AES | Truncated or non-Base64 input | Controlled error, never a traceback |
| T12 | RSA | Hybrid round trip at 1 KB and 10 MB | Data recovered exactly |
| T13 | RSA | Decrypt with a different private key | `DecryptionError` |
| T14 | RSA | Direct mode with 190 bytes and with 191 bytes | 190 works; 191 raises `InvalidInputError` |
| T15 | RSA | Garbage or truncated PEM | `InvalidKeyError` |
| T16 | RSA-PSS | Verify a valid signature; change one message character, the signature, or the public key | `True`, then `False` in each changed case |
| T17 | SHA-256 | `abc`; empty input; a file | `abc` gives `ba7816bf…`; file hash equals in-memory hash |
| T18 | Hash vs HMAC | An attacker edits the message and recomputes SHA-256 | The plain check passes against the attacker's hash; the HMAC check fails without the secret |
| T19 | HMAC | Wrong key, or changed message | Mismatch |
| T20 | Detector | `4539148803436467`, then the same with the last digit changed | High card finding, then no card finding |
| T21 | Detector | A 16-digit order ID that fails Luhn | No finding |
| T22 | Detector | A 14-digit number with month 13 | Not flagged as a national ID |
| T23 | Detector | `password: abc123`; `Meeting tomorrow at 5 in the library` | High; Low |
| T24 | Detector | A rule says High and the ML says Low | Final level High |
| T25 | Password model | `123456`; `Nile-Coffee-Train-92!`; any password under 8 characters | Weak; Strong; Weak |
| T26 | Recommender | Every row of the table in section 5.3 | Expected algorithm, tab and reason |
| T27 | Integration | The demo script: analyze, recommend, encrypt, flip one byte, decrypt | Decryption fails with `DecryptionError` |
| T28 | GUI | Manual checklist: empty fields, invalid inputs, all three result-bar states, window resize | No crash, clear messages, layout holds |
| T29 | Performance | Benchmarks below | Table and chart in the report |

### Performance benchmark

The benchmark shows why hybrid encryption exists. Each operation runs 10 times per size and the report gives the median, with the CPU and Python version recorded.

| Operation | Sizes | Reported |
| --- | --- | --- |
| AES-GCM encrypt and decrypt, with PBKDF2 included | 1 KB, 1 MB, 10 MB | Total time |
| PBKDF2 alone | Not size-dependent | Time per key derivation |
| Hybrid RSA encrypt and decrypt | 1 KB, 1 MB, 10 MB | Total time |
| Direct RSA | 1 KB, 1 MB, 10 MB | Time at 190 bytes; "not possible" above that |

### AI evaluation

- **Detector:** the rule layer must pass all test vectors above. The ML layer is scored on held-out templates and on the hand-written set, as defined in section 5.1.
- **Password model:** scored on a held-out split of the dataset, on 30 hand-labeled passwords, and against the zxcvbn baseline, as defined in section 5.2.
- **Reporting:** accuracy, per-class precision, recall and F1, and confusion matrices, generated by scripts in `training/` and pasted into the report without manual edits.

### Definition of done

- Automated tests T01 to T27 pass.
- Two team members sign off the manual checklist T28.
- The demo script runs end to end, offline, in a fresh virtual environment on a different team member's machine.

## 11. Security considerations

The application is a teaching prototype, so it follows standard practice where that is cheap and states its limits where it is not. These points belong in the report and in the answers to the instructor's questions.

### Design decisions and their reasons

| Decision | Reason |
| --- | --- |
| Modern algorithms come from the `cryptography` library, never hand-written | Home-made AES or RSA is almost always insecure. Only the classical ciphers are written by hand, and they are labeled insecure. |
| AES-GCM instead of ECB or CBC | ECB leaks patterns, and CBC hides patterns but does not detect tampering. GCM encrypts and authenticates. |
| Fresh random salt and nonce for every encryption | Reusing a nonce with the same key breaks GCM. A new salt also gives a new key each time. |
| PBKDF2 with 600,000 iterations | Each password guess costs the attacker the same work, which slows brute force. |
| One generic message for wrong password and modified data | GCM cannot tell the two apart, so any more specific message would be a guess. |
| `compare_digest` for hash and HMAC comparison | Constant-time comparison avoids timing leaks. |
| RSA-OAEP and RSA-PSS instead of raw RSA | Raw RSA is deterministic and malleable. Padding adds randomness and structure. |
| Hybrid RSA and AES | RSA can only encrypt 190 bytes with a 2048-bit key, and it is far slower than AES on large data. |
| Private keys exported with an optional passphrase | A leaked PEM file should not give away the key by itself. |
| No network access, no logging of passwords or plaintext | The data never leaves the machine and leaves no trace in log files. |

### Known limitations

- **Password strength caps security.** AES-256 has 2^256 keys, but an attacker tries likely passwords first, not every key. The Password Strength Model warns, and the user can still choose to proceed.
- **Plain hashes do not stop attackers.** SHA-256 alone detects accidental change only. HMAC and signatures are needed against someone who can modify the file and its hash.
- **The Detector can miss things.** Rules cover only known patterns, and the ML layer is trained on synthetic sentences. A Low result does not prove the text is safe.
- **A Luhn-valid number is not necessarily a real card.** The Detector flags it as a card anyway, because a false alarm costs less than a missed card.
- **Python cannot reliably wipe memory.** Passwords and keys may stay in memory after use, and the application does not defend against malware or a compromised machine.
- **The classical ciphers are broken.** Caesar has 25 keys, and Vigenère falls once the key length is guessed. They exist to teach, and the Recommender never suggests them.

## 12. Team, timeline and deliverables

The work splits into seven roles that own separate files, so people rarely edit the same code. Names and dates are placeholders until the team and the deadline are confirmed.

### Roles

| Role | Owns | Deliverables |
| --- | --- | --- |
| Classical and hashing | `crypto/classical.py`, `crypto/hashing.py` | Modules; tests T01 to T06 and T17 to T19 |
| Symmetric (AES) | `crypto/aes.py` | Module; tests T07 to T11; benchmark T29 |
| Asymmetric (RSA) | `crypto/rsa.py` | Module; tests T12 to T16 |
| Detector | `ai/detector.py`, `training/make_detector_data.py`, `training/train_detector.py` | Rules, dataset, trained model; tests T20 to T24; evaluation |
| Password and Recommender | `ai/password_model.py`, `ai/recommender.py`, `training/train_password.py` | Model and recommender; tests T25 and T26; evaluation |
| GUI | `gui/` | Five tabs, result bar, checklist T28 |
| Integration and QA | `services/controller.py`, `main.py`, `tests/` | Controller, T27, clean-machine run, demo script |

With 5 members, merge Classical, hashing and AES into one role, and Detector with Password and Recommender into another. With 8 members, add a report and presentation lead. Every member writes the report section for their own module and must be able to explain it, because the assignment grades understanding of the algorithms.

### Milestones

Week numbers are relative and assume about six weeks. Compress or stretch them once the deadline is known.

| Phase | Weeks | Output | Exit criterion |
| --- | --- | --- | --- |
| P0 Setup | 1 | Repository, virtual environment, `requirements.txt`, frozen interfaces from section 7 | Every module imports and the empty test files run |
| P1 Crypto core | 1 to 2 | All four crypto modules | Tests T01 to T19 pass |
| P2 AI data and models | 2 to 3 | Datasets, trained models saved in `ai/models/`, evaluation numbers | Tests T20 to T26 pass |
| P3 GUI | 3 to 4 | Five tabs wired to the controller | Every tab runs its main action |
| P4 Integration | 4 to 5 | Smart Scan to AES flow working end to end | T27 passes |
| P5 Testing and polish | 5 to 6 | Full matrix, benchmarks, bug fixes | Definition of done in section 10 met |
| P6 Report and demo | 6 | Report, slides, two rehearsals | Demo script runs without a failure twice in a row |

### Deliverables

- Source code repository with a README and `requirements.txt`.
- Trained models, training scripts and datasets.
- Test report with matrix results, AI metrics and benchmark.
- Written report covering the algorithms, AI features, GUI design, testing and security considerations.
- Presentation slides and the demo script.

### How the project meets the assessment rubric

| Criterion | Marks | How it is addressed | Where to look |
| --- | --- | --- | --- |
| Project idea and AI integration | 2.0 | The Detector, Password model and Recommender run inside the encryption workflow and change what the user does. Models are trained, saved, loaded and called by the GUI, so nothing is a placeholder. | Demo steps 1 to 3; section 5 |
| Understanding of cryptographic algorithms | 2.0 | Classical ciphers are hand-written. Every parameter and design choice has a stated reason, and hash, HMAC and signature are contrasted. | Sections 4 and 11; test T18 |
| Implementation and testing | 2.5 | 29 tests including failure cases, clear error messages and performance benchmarks. | Section 10 |
| GUI design and usability | 2.0 | Five consistent tabs, one result bar, input validation and next-steps messages. | Section 8 |
| Presentation and discussion | 1.5 | A fixed, rehearsed demo, and every member can explain their own module. | Demo script in section 9; roles above |

### Risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Synthetic Detector data gives misleading scores | Overstated accuracy | Split by template family, add a hand-written test set, and state in the report that the data is synthetic |
| Password dataset labels follow a simple rule | The model only relearns that rule | Compare with zxcvbn and check 30 hand-labeled passwords |
| Interfaces change mid-project | Modules stop fitting together | Freeze signatures in week 1; changes need the integration lead's approval |
| GUI freezes during key derivation | A poor demo | Worker threads and a spinner |
| The demo fails on another machine | Lost marks | Keep trained models in the repository, test in a fresh virtual environment, rehearse twice |
| A member is unavailable | A module has no owner | Every module has a second member who has reviewed the code |

### Future work

- A browser version with client-side encryption, so data still never reaches a server.
- Arabic text detection and an Arabic interface.
- Scanning PDF and Word files.
- A trained Recommender, for example a small decision tree, once there is usage data.
- Streaming encryption for files over 50 MB.

### Open questions

- [ ] What is the submission deadline? It sets the week numbers in the milestones.
- [ ] How many students are on the team, and who takes which role?
- [ ] Which public password-strength dataset will the team use?
- [ ] Does the instructor require a specific report format or language?
