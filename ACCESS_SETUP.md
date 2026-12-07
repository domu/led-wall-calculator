# Accessi v2

L'area commerciale è pubblica. L'area progetto richiede un account configurato nei Secrets Streamlit. Senza configurazione l'accesso è negato.

Generare sale e hash localmente, senza salvare password nel repository:

```python
import secrets, hashlib, getpass
salt = secrets.token_bytes(16)
password = getpass.getpass("Password: ")
print("salt =", salt.hex())
print("password_hash =", hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000).hex())
```

Inserire nei Secrets Streamlit (non committare):

```toml
[engineering_accounts.tecnico1]
role = "technician"
salt = "INSERIRE_SALE_HEX"
password_hash = "INSERIRE_HASH_HEX"
pdf = true

[engineering_accounts.tecnico2]
role = "technician"
salt = "INSERIRE_SALE_HEX"
password_hash = "INSERIRE_HASH_HEX"
pdf = false
```

Ripetere per ogni account, usando password uniche e sali diversi. Il ruolo admin attualmente ha accesso tecnico, non un pannello di amministrazione. Il flag pdf controlla il download dello schema di progetto, non il manuale o l'archivio JSON.

Login, logout e click di download sono registrati nel logger Python; configurare il livello INFO e una destinazione persistente per un audit affidabile. Il limite di tentativi è per sessione, non globale. Per esposizione pubblica in produzione usare autenticazione gestita e rate limiting centralizzato. Nessun invio email è implementato. Non pubblicare dati riservati in un repository pubblico.
