<p align="center">
  <img src="../assets/logo.png" alt="Sai Yatra Cargo Service Billing Logo" width="230" />
</p>

# Sai Yatra Cargo Service Billing (`v1.1.0`) — आसान हिंदी गाइड

यह आसान ऐप आपकी रोज़ की **Summary Sheet** भरने, अपने आप **Monthly Bill** बनाने, और एक क्लिक में **Print / PDF / Excel** निकालने के लिए बनाया गया है।  
आप इसे **Windows कंप्यूटर पर इंस्टॉल** करके या **ऑनलाइन Web App (कंप्यूटर और मोबाइल दोनों पर)** इस्तेमाल कर सकते हैं।

- **Windows Installer डाउनलोड करें (`v1.1.0` `.zip` — आसान डाउनलोड):** [Direct Download ZIP](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.zip) *(या [Direct EXE](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.exe))*
- **ऑनलाइन Web App (कंप्यूटर / मोबाइल):** `https://saiyatra-billing.pages.dev` *(या [Cloud Setup Guide](../web/CLOUD_SETUP.md))*
- **हिंदी वीडियो गाइड देखें:** [SaiYatraCargoBilling_Hindi_Runbook.mp4](SaiYatraCargoBilling_Hindi_Runbook.mp4)
- **English Guide:** [README.md](../README.md) · **Versions:** [CHANGELOG.md](../CHANGELOG.md)

---

## 1. ऐप कैसे शुरू करें?

### तरीका A — Windows कंप्यूटर पर इंस्टॉल करें (सिर्फ़ 1 बार)
1. **[SaiYatraCargoBilling_Setup_1.1.0.zip](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.zip)** डाउनलोड करें।
   - *अगर Chrome/Edge चेतावनी दे*, तो डाउनलोड के पास **`...` → Keep → Keep anyway** दबाएं।
2. ZIP फ़ाइल पर राइट-क्लिक करके **Extract All** करें, फिर अंदर वाली `SaiYatraCargoBilling_Setup_1.1.0.exe` पर डबल-क्लिक करें।
   - *अगर Windows "Windows protected your PC" दिखाए*, तो **More info → Run anyway** दबाएं।
3. **Next → Next → Install → Finish** दबाएं और Desktop से ऐप खोलें।

### तरीका B — सीधे Web App में खोलें (कंप्यूटर या मोबाइल पर)
1. Chrome/Edge में **`https://saiyatra-billing.pages.dev`** खोलें।
2. ऊपर दाईं तरफ **Sign In to Sync** पर क्लिक करके एक बार अपने Email और Password से लॉग-इन करें।
3. अब आप जो भी भरेंगे, वह अपने आप ऑनलाइन सेव होगा और दूसरे कंप्यूटर या मोबाइल पर भी दिखेगा।

---

## 2. बड़े अक्षर, हिंदी भाषा और Auto-Save (सबसे आसान फ़ीचर)

![हिंदी मोड और ऊपर की पट्टी](screenshots/08_hindi_mode_summary.png)

- **हिंदी / English बटन:** ऊपर दाईं तरफ **`हिंदी`** बटन दबाएं — सारे टैब और बटन आसान हिंदी में बदल जाएंगे *(प्रिंट किया गया A4 बिल हमेशा Blue Dart के लिए इंग्लिश फ़ॉर्मेट में ही निकलेगा)*।
- **अक्षर बड़े/छोटे करें (`A+` / `A-`):** अगर अक्षर छोटे लगें तो **`A+`** दबाकर बड़े कर लें।
- **Auto-Save (अपने आप सेव):** आपको बार-बार Save दबाने की ज़रूरत नहीं! कुछ भी लिखते ही 1 सेकंड में डेटा अपने आप सेव हो जाता है और ऊपर हरा **`✓ सेव हो गया` (`✓ Auto-Saved`)** दिखता है।
- **Auto-Load (अपने आप खुलना):** ऊपर से **गाड़ी (Vehicle)**, **महीना (Month)** या **साल (Year)** बदलते ही उस महीने का डेटा अपने आप खुल जाता है:
  - **हरा बैनर:** `✓ सेव किया गया डेटा दिख रहा है ... अंतिम सेव: तारीख़ और समय` — मतलब इस महीने का पुराना डेटा पहले से सेव है।
  - **पीला बैनर:** `डेटा उपलब्ध नहीं है ... भरने के लिए नई खाली शीट खुली है` — मतलब इस महीने के लिए अभी कुछ सेव नहीं है, आप लिखना शुरू कर सकते हैं।

---

## 3. हर महीने काम करने के 3 आसान स्टेप

### स्टेप 1 — रोज़ की शीट भरें (`1. Daily Summary Sheet`)

![Daily Summary Sheet](screenshots/01_summary_sheet.png)

1. हर तारीख़ के सामने **OPENING KM**, **CLOSING KM**, **OPENING TIME** और **CLOSING TIME** लिखें।
2. **TOTAL K.M.** अपने आप निकल आता है।
3. **रविवार अपने आप `SUNDAY` लिखा आता है।** अगर रविवार को गाड़ी चली हो, तो उस दिन का Opening KM लिख दें — लाइन **पीली** हो जाएगी और **`EXTRA`** अपने आप लिख जाएगा।
4. **Auto-fill next day's Opening KM** पर टिक लगा रहने दें — आज का Closing KM अगले दिन के Opening KM में अपने आप भर जाएगा।
5. अगर Closing KM गलती से Opening KM से कम लिखा गया तो लाइन **लाल** हो जाती है ताकि गलती तुरंत दिख जाए।
6. शीट भरने के बाद नीचे दाईं तरफ नीला **`अगला: महीने का बिल खोलें →` (`Next: Open Monthly Bill →`)** बटन दबाएं।

---

### स्टेप 2 — महीने का बिल जांचें (`2. Monthly Bill / Invoice`)

![Monthly Bill / Invoice](screenshots/02_monthly_bill.png)

1. **Working Days, Total KM और Extra Hours** अपने आप रोज़ की शीट से भर जाते हैं *(हाथ से बदलना हो तो ऊपर वाला हरा टिक हटा दें)*।
2. **Bill No, Bill Date, Client, Location, Vehicle No** जांच लें। नया बिल नंबर चाहिए तो **Auto Next #** दबाएं।
3. **NO OFF, NO ENTRY PERMISSION, PARKING** और नीचे **Rate & GST Settings** जांच लें।
4. दाईं तरफ **Live Bill Summary** में पूरा हिसाब, GST और **रुपये शब्दों में** अपने आप दिखते हैं।
5. **दस्तखत और मोहर (Signature & Stamp) ON/OFF:**
   - दाईं तरफ प्रिंट बटन के ठीक ऊपर **"Include Signature & Stamp on Print"** पर टिक लगाएं या हटाएं।
   - **टिक ON** → प्रिंट में आपके दस्तखत और मोहर छपकर आएंगे।
   - **टिक OFF** → दस्तखत की जगह खाली रहेगी ताकि हाथ से साइन कर सकें।

---

### स्टेप 3 — प्रिंट देखें और प्रिंट निकालें (`See Preview` / `Print Now`)

- **`प्रिंट देखें` (`See Preview`):** प्रिंट करने से पहले A4 पेज देख लें — **दोनों पेज एक साथ**, **सिर्फ़ बिल**, या **सिर्फ़ Summary Sheet**।
- **`प्रिंट करें` (`Print Now`):** सीधे अपने प्रिंटर से A4 पेज प्रिंट निकालें।
- **`PDF / Excel`:** PDF फ़ाइल या Excel (`.xlsx`) फ़ाइल सेव करें।

**प्रिंट कैसा दिखेगा (Sample A4 Output):**

| Monthly Bill (पेज 1) | Daily Summary Sheet (पेज 2) |
| :---: | :---: |
| ![Sample Bill Printout](screenshots/06_print_bill_sample.png) | ![Sample Summary Sheet Printout](screenshots/07_print_summary_sample.png) |

---

## 4. पुराने बिल और सेटिंग्स

### पुराने बिल (`3. Saved Bills & History`)
![Saved Bills & History](screenshots/03_saved_history.png)
- ऊपर **Search Bills** में बिल नंबर या गाड़ी नंबर लिखकर कोई भी पुराना बिल ढूंढें।
- **Open in Editor** से पुराना बिल खोलें, या **Copy to Next Month** से अगले महीने के लिए सारी सेटिंग कॉपी करें।

### सेटिंग्स (`4. Vehicles, Clients & Settings`)
![Vehicles & Rate Presets](screenshots/04_settings_vehicles.png)
- **Vehicles & Rate Presets:** नई गाड़ी जोड़ें और Monthly Rate, Base Days, Mileage, Fuel Rate एक बार सेव कर दें।
- **Clients:** ग्राहक का नाम, GSTIN, पता और Form ID जोड़ें या बदलें।
- **Company Profile & Signature:**

![Company Profile & Signature](screenshots/05_settings_company_signature.png)

  - कंपनी का नाम, पता, GSTIN, HSN, PAN, GST रेट और अगला बिल नंबर यहां से बदलें।
  - **"Print Signature & Stamp by Default"** से तय करें कि नए बिल में दस्तखत अपने आप ON रहें या OFF।

---

## याद रखने का सबसे आसान क्रम
**गाड़ी + महीना चुनें → रोज़ की शीट भरें → `अगला: महीने का बिल खोलें →` दबाएं → `प्रिंट देखें` → `प्रिंट करें`!**  
*(सब कुछ अपने आप सेव होता रहता है!)*

---

*`v1.1.0` · © 2026 Chaitanya Sharma — Sai Yatra Cargo Services. All Rights Reserved. यह ऐप केवल निजी / आंतरिक उपयोग के लिए बनाया गया है।*
