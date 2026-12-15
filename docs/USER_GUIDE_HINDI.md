<p align="center">
  <img src="../assets/logo.png" alt="Sai Yatra Cargo Service Billing Logo" width="240" />
</p>

# Sai Yatra Cargo Service Billing — आसान हिंदी गाइड

यह हल्का Windows डेस्कटॉप ऐप आपकी रोज़ की **Summary Sheet** भरने, अपने आप **Monthly Bill / Invoice** बनाने, और एक क्लिक में **Print / PDF / Excel** निकालने के लिए बनाया गया है।

- **Windows Installer डाउनलोड करें (`v1.1.0` `.zip` — आसान डाउनलोड):** [Direct Download ZIP](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.zip) *(या [Direct EXE](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.exe))*
- **Web Version (ऑनलाइन / मोबाइल + फ्री Cloud Sync गाइड):** [web/CLOUD_SETUP.md](../web/CLOUD_SETUP.md)
- **हिंदी वीडियो गाइड देखें:** [SaiYatraCargoBilling_Hindi_Runbook.mp4](SaiYatraCargoBilling_Hindi_Runbook.mp4)
- **English Guide:** [README.md](../README.md)

---

## 1. ऐप कैसे इंस्टॉल करें? (सिर्फ 1 मिनट)

दूसरे कंप्यूटर पर Python या Excel होने की ज़रूरत नहीं है।

1. **[SaiYatraCargoBilling_Setup_1.1.0.zip](https://github.com/chaitanya-sharmaa/billing/raw/main/releases/SaiYatraCargoBilling_Setup_1.1.0.zip)** डाउनलोड करें → उस पर राइट-क्लिक करके **Extract All** करें → अंदर वाली `SaiYatraCargoBilling_Setup_1.1.0.exe` पर डबल-क्लिक करें।
   - *अगर Chrome/Edge डाउनलोड रोके*, तो डाउनलोड के पास **`...` → Keep → Keep anyway** पर क्लिक करें।
2. फिर **Next → Next → Install → Finish** दबाएं।
   - *अगर Windows नीले रंग की चेतावनी ("Windows protected your PC") दिखाए*, तो **More info → Run anyway** पर क्लिक करें।
   - **Create a desktop shortcut** पर टिक लगा रहने दें ताकि डेस्कटॉप पर आइकन बन जाए।
3. डेस्कटॉप से **Sai Yatra Cargo Service Billing** ऐप खोलें।

> **आपका डेटा कहां सेव होता है?**
> आपके सारे बिल `%LOCALAPPDATA%\SaiYatraCargoBilling\data\billing.db` में सेव रहते हैं। नया कंप्यूटर लेने पर बस यही फ़ाइल कॉपी कर लें।

---

## 2. ऐप इस्तेमाल करने का आसान तरीका (हर सेक्शन)

### स्टेप 1: ऊपर से गाड़ी और महीना चुनें
ऐप खुलते ही सबसे ऊपर की पट्टी में:
1. **Vehicle** (गाड़ी नंबर) चुनें — जैसे `DL1LS- 8693 (D C T)`।
2. **Month** (महीना) और **साल** चुनें।
3. **Load / New Month** दबाएं।
   - उस महीने का बिल पहले से सेव होगा तो खुल जाएगा, नहीं तो नई खाली शीट बन जाएगी।

---

### स्टेप 2: पहला टैब — Daily Summary Sheet (रोज़ का हिसाब)

![Daily Summary Sheet](screenshots/01_summary_sheet.png)

1. हर तारीख़ के सामने **OPENING KM**, **CLOSING KM**, **OPENING TIME** और **CLOSING TIME** लिखें।
2. **TOTAL K.M.** अपने आप निकल आता है।
3. **रविवार अपने आप `SUNDAY` लिखा आता है।**
   - अगर गाड़ी रविवार को भी चली हो, तो उस दिन का Opening KM लिख दें — लाइन **पीली** हो जाएगी और `EXTRA` अपने आप लिख जाएगा।
4. **Auto-fill next day's Opening KM** पर टिक लगा रहने दें — इससे आज का Closing KM अगले दिन के Opening KM में अपने आप भर जाता है।
5. अगर गलती से Closing KM, Opening KM से कम लिखा गया तो लाइन **लाल** हो जाएगी ताकि गलती न हो।
6. सबसे नीचे **Total Working Days** और **Total KM** अपने आप दिखते हैं।

---

### स्टेप 3: दूसरा टैब — Monthly Bill / Invoice (महीने का बिल)

![Monthly Bill / Invoice](screenshots/02_monthly_bill.png)

1. **Working Days, Total KM और Extra Hours** अपने आप Summary Sheet से आ जाते हैं।
   - अगर आपको खुद हाथ से भरना है, तो ऊपर वाला टिक (**Auto-fill Working Days, Total KM & Extra Hours from Daily Summary Sheet**) हटा दें।
2. **Bill No, Bill Date, Client, Vehicle No, Form ID** जांच लें। नया बिल नंबर चाहिए तो **Auto Next #** दबाएं।
3. **NO OFF, NO ENTRY PERMISSION, PARKING** और **GST प्रकार (CGST + SGST / IGST / No GST)** चुनें।
4. दाईं तरफ **Live Bill Summary** में कुल रकम, GST और **रुपये शब्दों में** तुरंत दिखते हैं।
5. **दस्तखत और मोहर (Signature & Stamp) ON/OFF करने का बटन:**
   - दाईं तरफ प्रिंट बटन के ठीक ऊपर **"Include Signature & Stamp on Print"** का टिक है।
   - **टिक लगा रहेगा** → बिल और Summary Sheet दोनों पर आपके दस्तखत और मोहर छपकर आएंगे।
   - **टिक हटा देंगे** → दस्तखत की जगह खाली रहेगी (ताकि आप हाथ से साइन/स्टैम्प लगा सकें)।
6. **Save (Ctrl+S)** दबाकर बिल सेव करें।

---

### स्टेप 4: Print Preview, प्रिंट, PDF और Excel

- **Print Preview:** प्रिंट करने से पहले बिल देख लें — **Monthly Bill Only**, **Summary Sheet Only**, या **Both Pages (दोनों पेज एक साथ)**।
- **Print... (Ctrl+P):** सीधे अपने प्रिंटर पर A4 पेज प्रिंट करें।
- **Export:** **Save PDF** से PDF बनाएं, या **Export Excel Workbook (.xlsx)** से Excel फ़ाइल बनाएं।

**प्रिंट कैसा दिखेगा (Sample A4 Output):**

| Monthly Bill (पेज 1) | Daily Summary Sheet (पेज 2) |
| :---: | :---: |
| ![Sample Bill Printout](screenshots/06_print_bill_sample.png) | ![Sample Summary Sheet Printout](screenshots/07_print_summary_sample.png) |

---

### स्टेप 5: तीसरा टैब — Saved Bills & History (पुराने बिल)

![Saved Bills & History](screenshots/03_saved_history.png)

- यहां आपके सारे सेव किए हुए बिल दिखते हैं।
- ऊपर **Search Bills** में Bill No या गाड़ी नंबर लिखकर कोई भी बिल ढूंढें।
- **Open in Editor:** पुराना बिल दोबारा खोलकर बदलें या प्रिंट करें।
- **Copy to Next Month:** अगले महीने का बिल बनाने के लिए सारी सेटिंग एक क्लिक में कॉपी करें।

---

### स्टेप 6: चौथा टैब — Vehicles, Clients & Settings (सेटिंग्स)

![Vehicles & Rate Presets](screenshots/04_settings_vehicles.png)

1. **Vehicles & Rate Presets:** नई गाड़ी जोड़ें (**+ Add Vehicle**) और उसका Monthly Rate, Base Days, Mileage, Fuel Rate और Extra Hour Rate एक बार सेव कर दें।
2. **Clients:** नए ग्राहक का नाम, GSTIN, पता और Form ID जोड़ें या बदलें।
3. **Company Profile & Signature:**

![Company Profile & Signature](screenshots/05_settings_company_signature.png)

   - अपनी कंपनी का नाम, पता, GSTIN, HSN, PAN और अगला बिल नंबर (Next Bill Sequence) यहां से बदलें।
   - **"Print Signature & Stamp by Default"** से तय करें कि नए बिल में दस्तखत अपने आप ON रहें या OFF।
   - **Choose Image...** से नई मोहर/दस्तखत की फ़ोटो लगाएं, **Use Sheet Signature** से आपकी पुरानी शीट वाले दस्तखत वापस लाएं, या **Remove** से हटा दें।
   - बदलाव के बाद **Save Company Profile** ज़रूर दबाएं।

---

## याद रखने का आसान क्रम (हर महीने)
**Vehicle + Month चुनें → Daily Summary Sheet भरें → Monthly Bill जांचें → Signature टिक ON/OFF चुनें → Save → Print!**

---

*© 2026 Chaitanya Sharma — Sai Yatra Cargo Services. All Rights Reserved. यह ऐप केवल निजी / आंतरिक उपयोग के लिए बनाया गया है।*
