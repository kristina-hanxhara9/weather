---
name: ship
description: Prepare and launch the app on free hosting.
disable-model-invocation: true
---

1. Run the check skill, then the reviewer and ask-tester agents. Stop if anything serious fails.
2. Check the current Vercel docs for hosting a FastAPI backend with a Vite frontend in one repository. Do not rely on memory.
3. Confirm the footer shows the credits and "Demo only".
4. Confirm the GitHub repository will be public, since free automatic updates depend on it. List the files that will become public and ask the user for a clear yes.
5. Show the exact push and deploy commands and wait for a yes before each one.
6. After launch, open every API route and ask one question on the live site. Run the update workflow once by hand.
7. Give the user the link and say what will update by itself.
