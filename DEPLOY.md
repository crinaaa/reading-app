# Putting the reading app online with Azure

You'll end up with the app at an address like
`https://reading-app-crina.azurewebsites.net`, running on Azure with your
data in Azure SQL Database. Your computer can be off.

Plan for about an hour the first time. Do the steps in order.

**What it costs:** the web app uses the **Free (F1)** plan and the database
uses the **free database offer**. If you follow the settings below, nothing is
charged. Each section notes the setting that keeps it free.

---

## 1. Put the code on GitHub

Azure takes the code from GitHub and updates the site every time you push.

1. Create an account at https://github.com if you don't have one.
2. Click **New repository**. Name it `reading-app`, choose **Private**, and
   don't add a README or .gitignore. Click **Create repository**.
3. In PowerShell, inside your `reading-app` folder (the one with `manage.py`),
   using your own GitHub username:

       git add .
       git commit -m "Ready for Azure"
       git branch -M main
       git remote add origin https://github.com/YOUR-USERNAME/reading-app.git
       git push -u origin main

   A browser window asks you to sign in to GitHub the first time.
4. Check that no password went to GitHub:

       git ls-files | findstr env

   You should see only `.env.example`. If `.env` appears, stop and ask for help.

## 2. Get Azure for Students

1. Go to https://azure.microsoft.com/free/students and sign up with your
   university email. Choose **Azure for Students**, not "Starter".
2. Open https://portal.azure.com. This is where everything below happens.

## 3. Create the database

1. In the portal's search bar, type **Azure SQL** and open it. Click
   **Create**, then under **SQL databases** choose **Single database**.
2. If you see a banner offering a free database, click **Apply offer**.
   The cost summary on the right should say **$0**.
3. **Basics** tab:
   - **Resource group:** click *Create new* and call it `reading-app`.
     Everything for this app goes in this group.
   - **Database name:** `ReadingApp`
   - **Server:** click *Create new*.
     - **Server name:** something unique, such as `reading-app-crina`.
       Write down the full name: `reading-app-crina.database.windows.net`.
     - **Location:** one near you, such as *West Europe*. Use the same
       region for the web app later.
     - **Authentication:** *Use SQL authentication*. Choose an admin login,
       such as `readingadmin`, and a long password. Save both in a password
       manager.
   - **Behavior when free limit reached:** choose **Auto-pause the database
     until next month**. This is what guarantees you're never charged.
4. **Networking** tab:
   - **Connectivity method:** Public endpoint
   - **Allow Azure services and resources to access this server:** Yes
   - **Add current client IP address:** Yes (so your computer can reach it)
5. Click **Review + create**, then **Create**. It takes a few minutes.

**About sleeping:** the free database pauses after an hour without use. The
first visit after that waits up to a minute while it wakes up. The app keeps
retrying, so just wait or refresh.

## 4. Copy your data to Azure

This moves your accounts, shelves, reviews, diary and books.

1. In your `reading-app` folder, create a file named `.env.azure` (Git ignores
   it) with your own values:

       DB_ENGINE=sqlserver
       DB_NAME=ReadingApp
       DB_HOST=reading-app-crina.database.windows.net
       DB_USER=readingadmin
       DB_PASSWORD=your-database-password
       DB_TRUST_SERVER_CERTIFICATE=false

2. In PowerShell, with `(venv)` showing, save everything from your local
   database to a file:

       python -X utf8 manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.permission -e admin.logentry -e sessions -o backup.json

3. Point this terminal at Azure, create the tables there and load the file:

       $env:READING_ENV=".env.azure"
       python manage.py migrate
       python -X utf8 manage.py loaddata backup.json
       Remove-Item Env:READING_ENV

   The last line points the terminal back at your local database. Always run
   it when you're done with Azure.

If `migrate` can't connect, your home address may have changed: in the portal,
open your SQL **server**, go to **Networking**, click **Add your client IPv4
address**, and **Save**.

## 5. Create the web app

1. In the portal search, type **App Services**, click **Create**, then
   **Web App**.
2. **Basics** tab:
   - **Resource group:** `reading-app`
   - **Name:** something unique, such as `reading-app-crina`. This becomes
     your address.
   - **Publish:** Code
   - **Runtime stack:** Python 3.12
   - **Operating system:** Linux
   - **Region:** the same as the database
   - **Pricing plan:** click *Explore pricing plans* and choose **Free F1**.
3. **Deployment** tab: turn on **Continuous deployment**, sign in to GitHub,
   and choose your account, the `reading-app` repository and the `main`
   branch.
4. Click **Review + create**, then **Create**.

Azure adds a file to your GitHub repository that does the deploying. Get it on
your computer too, so your next push doesn't clash:

    git pull

## 6. Tell the web app its settings

1. Make a secret key. In PowerShell:

       python -c "import secrets; print(secrets.token_urlsafe(50))"

2. Open your web app in the portal. Go to **Settings → Environment
   variables**. On the **App settings** tab, add each of these with
   **+ Add**:

   | Name | Value |
   |---|---|
   | `SECRET_KEY` | the key from step 1 |
   | `DB_ENGINE` | `sqlserver` |
   | `DB_NAME` | `ReadingApp` |
   | `DB_HOST` | `reading-app-crina.database.windows.net` |
   | `DB_USER` | your database admin login |
   | `DB_PASSWORD` | your database password |
   | `DB_TRUST_SERVER_CERTIFICATE` | `false` |
   | `MEDIA_ROOT` | `/home/media` |
   | `TIME_ZONE` | `Europe/Bucharest` |
   | `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` (it may already be there) |

   Click **Apply**, then **Confirm**.

3. Go to **Settings → Configuration → General settings**:
   - **Startup Command:** `bash startup.sh`
   - **HTTPS Only:** On

   Click **Save**. The app restarts.

## 7. Open it

Go to `https://reading-app-crina.azurewebsites.net` (with your own name).

The very first load can take one or two minutes: the app starts, sets up its
tables and wakes the database. Log in with your usual account.

On your phone, open the same address and use **Add to Home screen**.

## Updating the site later

Work on your computer as usual. When something works:

    git add .
    git commit -m "What you changed"
    git push

GitHub deploys it automatically in a few minutes. You can watch it on your
repository's **Actions** tab: a green tick means it's live.

## If something goes wrong

- **See what happened:** in the portal, open the web app and choose
  **Monitoring → Log stream**. Errors appear there.
- **"Application Error" page:** check the Log stream. A wrong database
  setting is the usual cause. Compare the values in step 6.
- **Slow first page:** the app or the database was asleep. Refresh after a
  minute.
- **"Quota exceeded":** the Free F1 plan allows 60 minutes of processing per
  day. That's plenty for a few people, but if you hit it often, switch to
  **Basic B1** under **App Service plan → Scale up**. Your student credit
  pays for it.
- **The site stopped near the end of the month:** the free database used its
  monthly allowance and paused until the 1st. You can watch it under the
  database's **Overview → Free amount remaining**.
- **A budget alarm:** under **Cost Management → Budgets**, create a budget of
  $5 with an email alert, so you hear about any charge straight away.

## Importing Open Library books into Azure

Run the import from your computer, pointed at Azure:

    $env:READING_ENV=".env.azure"
    python manage.py import_openlibrary "C:\Users\Crina\Downloads\openlibrary"
    Remove-Item Env:READING_ENV
