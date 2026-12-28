
on 18th Dec 2026,
Setup: Debian 13 VM (VirtualBox), Docker, Keycloak 26.8.2 (start-dev).
iam.py was run locally with SSH_PASSWORD=test. The generated
/tmp/suascorp.json was imported with --import-realm in a fresh container.
The VM install script itself was not running (needs Packer/QEMU).

Test- results:
iam.py runs without errors | OK (only SyntaxWarnings from lab webserver.py) 
Different weaknesses per run | OK |
Realm import with lab identities (identities.py) | OK, 7-11 users imported |
Normal user login with strong password | OK |
 W2: self registration | OK, anyone can register as user with user credentials  |
 W3: weak employee password login | OK, weak user could log in to account console |
 W5: secret in user attribute | OK in admin console (Users > Attributes), after enabling unmanaged attributes |
 W5: visible to the employee themselves | No, not shown in account console |
 W4: realm-admin employee | OK realm-admin employee can open the admin console and reset the another user password |
 W6: TLS / HTTP | Not tested yet (needs real VM) |

**findiing
- Keycloak imports the realm only into a fresh container
  (strategy IGNORE_EXISTING). For every new test: docker rm, then docker run.
- W5 is only reachable through the admin console, i.e. after W1 or W4.
- The unmanaged attribute setting is lost with a new container and must be
  set again (the install script does this automatically).

next step is to test W6 and W4

