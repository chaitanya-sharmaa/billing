# Free Web Hosting & Cloud Sync Setup (5 Minutes — ₹0 Forever)

This guide shows how to host **Sai Yatra Cargo Service Billing** online for free using **GitHub Pages** and sync your bills across PC and Phone using **Google Firebase (Spark Free Plan — no credit card, never pauses)**.

---

## Part 1: Publish the Web App Free on GitHub Pages (1 Minute)

1. Open your repository: **https://github.com/chaitanya-sharmaa/billing**
2. Click **Settings** (top tab) → **Pages** (left sidebar).
3. Under **Build and deployment → Source**, choose **GitHub Actions**.
4. Go to **Actions** tab → click **Deploy Web App to GitHub Pages** → **Run workflow** (or push any change).
5. In ~30 seconds, your web app is live at:
   **`https://chaitanya-sharmaa.github.io/billing/`**

*(You can already use it immediately in Local Mode — it saves bills in your browser! To sync across multiple PCs and phones with login, do Part 2 below.)*

---

## Part 2: Enable Free Cloud Sync & Login with Firebase (4 Minutes)

1. Go to **[https://console.firebase.google.com](https://console.firebase.google.com)** and sign in with your Google account.
2. Click **Create a project** → name it `sai-yatra-billing` → disable Google Analytics (optional) → **Create project**. (Free **Spark Plan** is automatic.)
3. **Turn on Login:**
   - Left menu → **Build → Authentication** → **Get started**.
   - Click **Email/Password** → turn **Enable** ON → **Save**.
4. **Create Database:**
   - Left menu → **Build → Firestore Database** → **Create database**.
   - Pick location **`asia-south1` (Mumbai)** → Start in **Production mode** → **Create**.
   - Open the **Rules** tab, replace the rules with the contents of [`web/firestore.rules`](firestore.rules), and click **Publish**:
     ```
     rules_version = '2';
     service cloud.firestore {
       match /databases/{database}/documents {
         match /users/{userId}/{document=**} {
           allow read, write: if request.auth != null && request.auth.uid == userId;
         }
       }
     }
     ```
5. **Copy Web Config:**
   - Click the **gear icon** (top-left) → **Project settings** → scroll to **Your apps** → click **`</>` (Web)** → name it `billing-web` → **Register app**.
   - Copy the `firebaseConfig` object (`apiKey`, `authDomain`, `projectId`, `storageBucket`, `messagingSenderId`, `appId`).
6. **Connect the App (choose either way):**
   - **Recommended (works on every device automatically):** Paste those 6 values into `web/firebase-config.js` in GitHub and commit!
   - **Quick test on 1 browser:** Open your live web app → click **"Local Mode · Connect Cloud"** (top right) → paste the JSON → **Save & Connect Firebase**.
7. Click **Sign In / Create Account** with your email & password — done! Now any bill you save on your office PC appears instantly on your phone or home PC.

---

# हिंदी में आसान सेटअप गाइड (मुफ़्त Hosting + Cloud Sync)

### भाग 1: GitHub Pages पर फ्री वेबसाइट चालू करें (1 मिनट)
1. **https://github.com/chaitanya-sharmaa/billing** खोलें।
2. ऊपर **Settings** → बाईं तरफ **Pages** पर क्लिक करें।
3. **Source** में **GitHub Actions** चुनें।
4. **Actions** टैब में जाकर **Deploy Web App to GitHub Pages → Run workflow** चला दें।
5. 30 सेकंड में आपका ऐप ऑनलाइन हो जाएगा: **`https://chaitanya-sharmaa.github.io/billing/`**

### भाग 2: फ्री Firebase Cloud Sync और Login चालू करें (4 मिनट)
1. **[https://console.firebase.google.com](https://console.firebase.google.com)** पर अपने Google अकाउंट से लॉग-इन करें और नया प्रोजेक्ट (`sai-yatra-billing`) बनाएं (यह बिल्कुल फ्री है)।
2. बाईं तरफ **Authentication → Email/Password** चालू (Enable) करें।
3. बाईं तरफ **Firestore Database → Create database** चुनें (लोकेशन **Mumbai / asia-south1** चुनें)।
4. Firestore के **Rules** टैब में [`web/firestore.rules`](firestore.rules) वाला कोड पेस्ट करके **Publish** दबाएं (इससे सिर्फ़ आप ही अपने बिल देख पाएंगे)।
5. **Project Settings → Your apps → Web (`</>`)** से `firebaseConfig` कॉपी करें।
6. इसे `web/firebase-config.js` में पेस्ट करके GitHub पर सेव कर दें (या ऐप में ऊपर दाईं तरफ **Connect Cloud** बटन दबाकर पेस्ट करें)।
7. अब अपने Email और Password से **Create Account / Sign In** करें — आपके सारे बिल अब हर कंप्यूटर और मोबाइल पर अपने आप सेव और सिंक होंगे!
