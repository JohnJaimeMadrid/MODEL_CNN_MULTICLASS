# First admin of the system must be manualy seeded.

```
INSERT INTO users(email, hashed_password, username, role, created_at) VALUES(FIRST_ADMIN_EMAIL, FIRST_ADMIN_PASS, FIRST_ADMIN_USERNAME,'admin', DATETIME('now'))
```