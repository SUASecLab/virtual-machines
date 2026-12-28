#!/usr/bin/env python3
# First prototype of the IAM VM generator (W2, W3, W7)
import json, random, secrets, string

TEMPLATE = "realm-template.json"
OUTPUT = "keycloak-import/suascorp.json"
ANSWER_KEY = "answer-key.json"

WEAK_PASSWORDS = ["summer2024", "password1", "welcome123", "qwerty123", "letmein1"]
EMPLOYEES = [("anna", "schmidt"), ("max", "mueller"), ("lena", "weber"),
             ("tom", "fischer"), ("sara", "wagner")]

def random_string(length=20):
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))

with open(TEMPLATE) as f:
    realm = json.load(f)

answer = {"weaknesses": []}

# W2: self-registration (40%)
realm["registrationAllowed"] = random.random() < 0.4
if realm["registrationAllowed"]:
    answer["weaknesses"].append("W2")

# W7: brute-force protection off (30%)
realm["bruteForceProtected"] = not (random.random() < 0.3)
if not realm["bruteForceProtected"]:
    answer["weaknesses"].append("W7")

# Employees, W3: one employee gets a weak password (30%)
weak_employee = random.choice(EMPLOYEES) if random.random() < 0.3 else None
realm["users"] = []
for first, last in EMPLOYEES:
    username = f"{first}.{last}"
    if (first, last) == weak_employee:
        password = random.choice(WEAK_PASSWORDS)
        answer["weaknesses"].append("W3")
        answer["W3_user"] = username
    else:
        password = random_string()
    realm["users"].append({
        "username": username,
        "enabled": True,
        "firstName": first.capitalize(),
        "lastName": last.capitalize(),
        "email": f"{username}@suascorp.local",
        "realmRoles": ["default-roles-suascorp"],
        "credentials": [{"type": "password", "value": password, "temporary": False}],
    })
    answer.setdefault("passwords", {})[username] = password

with open(OUTPUT, "w") as f:
    json.dump(realm, f, indent=2)
with open(ANSWER_KEY, "w") as f:
    json.dump(answer, f, indent=2)

print("Generated realm with weaknesses:", answer["weaknesses"])


