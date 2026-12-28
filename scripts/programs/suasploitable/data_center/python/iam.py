#!/bin/env python3

# IAM VM (Group 04): Keycloak identity provider with randomized weaknesses.
# Follows the structure of cloud.py. Weakness IDs (W1-W8) match our proposal.

from configuration import *
import environment
import identities
import json
import password
import shlex
import webserver
from random import choice

KEYCLOAK_IMAGE = "quay.io/keycloak/keycloak:26.8.2"
REALM = "suascorp"
TEMPLATE = "/tmp/realm-template.json"
REALM_FILE = "/tmp/suascorp.json"

config = Configuration()

# Unattended upgrades
config = environment.unattended(config)

# SSH (lab helper: password auth is an initial-access path)
config = environment.ssh(config)

# Docker (lab helper: exposed TCP socket is an initial-access path)
config = environment.docker(config)

# W8: Linux accounts for the employees (lab helper, 15% weak password each)
config = identities.generate_identities(config)
employees = config.conf_dict["identities"]

# Load the realm exported from Keycloak
with open(TEMPLATE) as f:
    realm = json.load(f)

# W1: weak Keycloak admin password (30%, initial access)
if config.gacha.pull(30, True):
    config.conf_dict["keycloak"]["admin"]["password_type"] = "insecure"
    config.conf_dict["keycloak"]["admin"]["password"] = password.insecure_password()
    config.flags.append(config.conf_dict["keycloak"]["admin"]["password"])
else:
    config.conf_dict["keycloak"]["admin"]["password_type"] = "secure"
    config.conf_dict["keycloak"]["admin"]["password"] = password.secure_password()
config.conf_dict["keycloak"]["admin"]["username"] = "admin"
admin_password = config.conf_dict["keycloak"]["admin"]["password"]

# W2: self-registration enabled (40%, initial access)
if config.gacha.pull(40, True):
    realm["registrationAllowed"] = True
    config.flags.append("registrationAllowed")
else:
    realm["registrationAllowed"] = False
config.conf_dict["keycloak"]["registration_allowed"] = realm["registrationAllowed"]

# W7: brute-force protection disabled (30%)
if config.gacha.pull(30):
    realm["bruteForceProtected"] = False
    config.flags.append("bruteForceProtected")
else:
    realm["bruteForceProtected"] = True
config.conf_dict["keycloak"]["brute_force_protected"] = realm["bruteForceProtected"]

# Keycloak users = the same employees that have Linux accounts
realm["users"] = []
for employee in employees:
    realm["users"].append({
        "username": employee["userName"],
        "enabled": True,
        "firstName": employee["firstName"],
        "lastName": employee["lastName"],
        "email": f'{employee["userName"]}@suaseclab.de',
        "emailVerified": True,
        "realmRoles": [f"default-roles-{REALM}"],
        "credentials": [{"type": "password",
                         "value": password.secure_password(),
                         "temporary": False}],
    })

# W3: one employee has a weak Keycloak password (30%, initial access)
if config.gacha.pull(30, True):
    user = choice(realm["users"])
    weak = password.insecure_password()
    user["credentials"][0]["value"] = weak
    config.conf_dict["keycloak"]["weak_user"]["username"] = user["username"]
    config.conf_dict["keycloak"]["weak_user"]["password"] = weak
    config.flags.append(weak)
else:
    config.conf_dict["keycloak"]["weak_user"]["username"] = None

# W4: one employee wrongly has the realm-admin role (30%)
if config.gacha.pull(30):
    user = choice(realm["users"])
    user["clientRoles"] = {"realm-management": ["realm-admin"]}
    config.conf_dict["keycloak"]["realm_admin_user"] = user["username"]
    config.flags.append("realm-admin")
else:
    config.conf_dict["keycloak"]["realm_admin_user"] = None

# W5: secret stored in a user attribute (50%)
if config.gacha.pull(50):
    user = choice(realm["users"])
    secret = password.secure_password()
    user["attributes"] = {"notes": [f"VPN PIN: {secret}"]}
    config.conf_dict["keycloak"]["secret_attribute_user"] = user["username"]
    config.flags.append(secret)
else:
    config.conf_dict["keycloak"]["secret_attribute_user"] = None

# Record all Keycloak passwords in the answer key
for user in realm["users"]:
    config.conf_dict["keycloak"]["users"][user["username"]] = user["credentials"][0]["value"]

# W6: TLS (70%) or plain HTTP
https_options = ""
if config.gacha.pull(70):
    config.conf_dict["keycloak"]["tls"] = True
    realm["sslRequired"] = "external"
    config = webserver.tls(config)
    config.install_script += """
chmod 644 /srv/certs/cert.pem /srv/certs/key.pem
    """
    https_options = ("-p 8443:8443 -v /srv/certs:/opt/keycloak/conf/certs:ro "
                     "-e KC_HTTPS_CERTIFICATE_FILE=/opt/keycloak/conf/certs/cert.pem "
                     "-e KC_HTTPS_CERTIFICATE_KEY_FILE=/opt/keycloak/conf/certs/key.pem ")
else:
    config.conf_dict["keycloak"]["tls"] = False
    realm["sslRequired"] = "none"
    config.flags.append("TLS")

# Write the generated realm (moved into place by the install script)
with open(REALM_FILE, "w") as f:
    json.dump(realm, f, indent=2)

kcadm = "docker exec keycloak /opt/keycloak/bin/kcadm.sh"

# Start Keycloak and import the realm
config.install_script += f"""
mkdir -p /srv/keycloak/import
mv {REALM_FILE} /srv/keycloak/import/{REALM}.json
chmod 644 /srv/keycloak/import/{REALM}.json
systemctl start docker

docker run -d --name keycloak --restart unless-stopped -p 8080:8080 \\
    {https_options}-e KC_BOOTSTRAP_ADMIN_USERNAME=admin \\
    -e KC_BOOTSTRAP_ADMIN_PASSWORD={shlex.quote(admin_password)} \\
    -v /srv/keycloak/import:/opt/keycloak/data/import \\
    {KEYCLOAK_IMAGE} start-dev --import-realm

# Wait until the realm is available (max. 5 minutes)
for i in $(seq 1 60); do
    curl -sf http://localhost:8080/realms/{REALM} > /dev/null && break
    sleep 5
done

# Log in with the admin CLI
{kcadm} config credentials --server http://localhost:8080 --realm master \\
    --user admin --password {shlex.quote(admin_password)}
"""

# Without TLS, the master realm must also accept HTTP from Kali
if not config.conf_dict["keycloak"]["tls"]:
    config.install_script += f"""
{kcadm} update realms/master -s sslRequired=NONE
"""

# W5 needs unmanaged attributes enabled, otherwise Keycloak hides them
if config.conf_dict["keycloak"]["secret_attribute_user"]:
    config.install_script += f"""
{kcadm} get users/profile -r {REALM} > /tmp/up.json
python3 -c "import json; d = json.load(open('/tmp/up.json')); d['unmanagedAttributePolicy'] = 'ENABLED'; json.dump(d, open('/tmp/up.json', 'w'))"
docker exec -i keycloak /opt/keycloak/bin/kcadm.sh update users/profile -r {REALM} -f - < /tmp/up.json
rm -f /tmp/up.json
"""

# Remove the realm file (it contains all passwords) and the CLI login
config.install_script += f"""
rm -f /srv/keycloak/import/{REALM}.json
docker exec keycloak rm -f /opt/keycloak/.keycloak/kcadm.config
"""

# Joker
config = password.joker(config)

# Change vagrant password
config = environment.change_vagrant_password(config)

# Write configuration
config.write_configuration()
