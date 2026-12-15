/**
 * Unified Storage Layer:
 * - Cloud Mode (Firebase Auth + Firestore) when Firebase config is provided (syncs across PC & Phone!)
 * - Local Mode (localStorage) fallback so the app works immediately offline or before Firebase setup.
 */

import { FIREBASE_CONFIG, isFirebaseConfigured } from "../firebase-config.js";

const LOCAL_KEY = "sai_yatra_billing_store_v1";
const CUSTOM_FB_KEY = "sai_yatra_custom_firebase_cfg_v1";

export function defaultCompanyProfile() {
  return {
    name: "SAI YATRA CARGO SERVICES",
    short_name: "SAI YATRA CARGO SERVICE",
    address_line1: "Plot No 101 A , Pratap Nagar , Jail Road",
    address_line2: "New Delhi -110064 ,Mobile :8010191096",
    table_address_line1: "PLOT NO 101 A PRATAP NAGAR",
    table_address_line2: "JAIL ROAD NEW DELHI 110064",
    gstin: "07AOFPS7020 F1Z1",
    hsn_code: "996601",
    pan: "AOFPS7020F",
    default_cgst_rate: 9,
    default_sgst_rate: 9,
    default_igst_rate: 18,
    signature_image: "builtin", // "builtin" | dataURL | ""
    show_signature: true,
    next_bill_seq: 64,
  };
}

export function defaultClients() {
  return [
    {
      id: "cli_bluedart",
      name: "BLUE DART EXPRESS LIMITED",
      header_name: "M/S BLUE DART EXPRESS LIMITED.",
      gstin: "07AAACB0446L1ZU",
      address_line1: "4TH FLOOR ELEGENCE TOWER DISTRICT CENTRE",
      address_line2: "JASOLA NEW DELHI - 110025",
      default_form_id: "1083399",
      tax_mode: "CGST_SGST",
    },
  ];
}

export function defaultVehicles() {
  return [
    {
      id: "veh_8693",
      vehicle_no: "DL1LS- 8693",
      vehicle_type: "EECO",
      vehicle_config: "",
      location: "D C T",
      client_id: "cli_bluedart",
      monthly_rate: 29500,
      base_days: 26,
      mileage: 13,
      fuel_rate: 57.98,
      base_fuel_rate: 0,
      use_fs_diff: false,
      extra_hour_rate: 25,
      default_no_off: 1500,
      default_no_entry: 592.3,
      default_parking: 0,
    },
    {
      id: "veh_9121",
      vehicle_no: "DL1LS-9121",
      vehicle_type: "EECO",
      vehicle_config: "",
      location: "V E D",
      client_id: "cli_bluedart",
      monthly_rate: 29500,
      base_days: 26,
      mileage: 13,
      fuel_rate: 57.98,
      base_fuel_rate: 0,
      use_fs_diff: false,
      extra_hour_rate: 25,
      default_no_off: 1500,
      default_no_entry: 592.3,
      default_parking: 0,
    },
  ];
}

export function defaultDataBundle() {
  return {
    company: defaultCompanyProfile(),
    clients: defaultClients(),
    vehicles: defaultVehicles(),
    records: [],
  };
}

export function getActiveFirebaseConfig() {
  if (isFirebaseConfigured()) return FIREBASE_CONFIG;
  try {
    const saved = JSON.parse(localStorage.getItem(CUSTOM_FB_KEY) || "null");
    if (saved && saved.apiKey && saved.projectId) return saved;
  } catch (_) {}
  return null;
}

export function saveCustomFirebaseConfig(cfg) {
  if (!cfg) {
    localStorage.removeItem(CUSTOM_FB_KEY);
  } else {
    localStorage.setItem(CUSTOM_FB_KEY, JSON.stringify(cfg));
  }
}

export class BillingStore {
  constructor() {
    this.mode = "local"; // "cloud" | "local"
    this.user = null;
    this.data = defaultDataBundle();
    this._fb = null;
    this._auth = null;
    this._db = null;
  }

  async initFirebaseIfAvailable(onAuthChange) {
    const cfg = getActiveFirebaseConfig();
    if (!cfg) {
      this._loadLocal();
      return false;
    }
    try {
      const [{ initializeApp }, authMod, fsMod] = await Promise.all([
        import("https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js"),
        import("https://www.gstatic.com/firebasejs/13.5.1/firebase-auth.js"),
        import("https://www.gstatic.com/firebasejs/13.5.1/firebase-firestore.js"),
      ]);
      const app = initializeApp(cfg);
      this._auth = authMod.getAuth(app);
      this._db = fsMod.getFirestore(app);
      this._fb = { authMod, fsMod };

      authMod.onAuthStateChanged(this._auth, async (user) => {
        this.user = user;
        if (user) {
          this.mode = "cloud";
          await this.loadFromCloud();
        } else {
          this.mode = "local";
          this._loadLocal();
        }
        if (onAuthChange) onAuthChange(user);
      });
      return true;
    } catch (err) {
      console.error("Firebase init failed, using local mode:", err);
      this._loadLocal();
      return false;
    }
  }

  async signIn(email, password) {
    if (!this._fb) throw new Error("Firebase is not configured yet.");
    const cred = await this._fb.authMod.signInWithEmailAndPassword(this._auth, email, password);
    return cred.user;
  }

  async signUp(email, password) {
    if (!this._fb) throw new Error("Firebase is not configured yet.");
    const cred = await this._fb.authMod.createUserWithEmailAndPassword(this._auth, email, password);
    return cred.user;
  }

  async signOut() {
    if (this._fb && this._auth) {
      await this._fb.authMod.signOut(this._auth);
    }
    this.user = null;
    this.mode = "local";
    this._loadLocal();
  }

  _loadLocal() {
    try {
      const raw = localStorage.getItem(LOCAL_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        this.data = {
          company: { ...defaultCompanyProfile(), ...(parsed.company || {}) },
          clients: Array.isArray(parsed.clients) && parsed.clients.length ? parsed.clients : defaultClients(),
          vehicles: Array.isArray(parsed.vehicles) && parsed.vehicles.length ? parsed.vehicles : defaultVehicles(),
          records: Array.isArray(parsed.records) ? parsed.records : [],
        };
        return;
      }
    } catch (_) {}
    this.data = defaultDataBundle();
    this._saveLocal();
  }

  _saveLocal() {
    localStorage.setItem(LOCAL_KEY, JSON.stringify(this.data));
  }

  async loadFromCloud() {
    if (!this._db || !this.user) return;
    const { doc, getDoc, collection, getDocs } = this._fb.fsMod;
    const uid = this.user.uid;

    const metaRef = doc(this._db, "users", uid, "settings", "bundle");
    const metaSnap = await getDoc(metaRef);
    const meta = metaSnap.exists() ? metaSnap.data() : null;

    const recsSnap = await getDocs(collection(this._db, "users", uid, "records"));
    const records = [];
    recsSnap.forEach((d) => records.push({ id: d.id, ...d.data() }));
    records.sort((a, b) => (b.year - a.year) || (b.month - a.month) || String(b.updated_at || "").localeCompare(String(a.updated_at || "")));

    if (!meta) {
      this.data = defaultDataBundle();
      this.data.records = records;
      await this.saveSettings();
    } else {
      this.data = {
        company: { ...defaultCompanyProfile(), ...(meta.company || {}) },
        clients: Array.isArray(meta.clients) && meta.clients.length ? meta.clients : defaultClients(),
        vehicles: Array.isArray(meta.vehicles) && meta.vehicles.length ? meta.vehicles : defaultVehicles(),
        records,
      };
    }
    this._saveLocal();
  }

  async saveSettings() {
    this._saveLocal();
    if (this.mode === "cloud" && this._db && this.user) {
      const { doc, setDoc } = this._fb.fsMod;
      const metaRef = doc(this._db, "users", this.user.uid, "settings", "bundle");
      await setDoc(metaRef, {
        company: this.data.company,
        clients: this.data.clients,
        vehicles: this.data.vehicles,
        updated_at: new Date().toISOString(),
      });
    }
  }

  async saveRecord(record) {
    const now = new Date().toISOString().replace("T", " ").slice(0, 19);
    record.updated_at = now;
    if (!record.id) {
      record.id = `rec_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    }
    const idx = this.data.records.findIndex((r) => r.id === record.id);
    if (idx >= 0) this.data.records[idx] = structuredClone(record);
    else this.data.records.unshift(structuredClone(record));

    this._saveLocal();
    if (this.mode === "cloud" && this._db && this.user) {
      const { doc, setDoc } = this._fb.fsMod;
      const ref = doc(this._db, "users", this.user.uid, "records", record.id);
      await setDoc(ref, structuredClone(record));
    }
    return record.id;
  }

  async deleteRecord(recordId) {
    this.data.records = this.data.records.filter((r) => r.id !== recordId);
    this._saveLocal();
    if (this.mode === "cloud" && this._db && this.user) {
      const { doc, deleteDoc } = this._fb.fsMod;
      await deleteDoc(doc(this._db, "users", this.user.uid, "records", recordId));
    }
  }

  exportBackupJson() {
    return JSON.stringify(this.data, null, 2);
  }

  async importBackupJson(jsonText) {
    const parsed = JSON.parse(jsonText);
    if (!parsed || typeof parsed !== "object") throw new Error("Invalid backup file.");
    this.data = {
      company: { ...defaultCompanyProfile(), ...(parsed.company || {}) },
      clients: Array.isArray(parsed.clients) && parsed.clients.length ? parsed.clients : defaultClients(),
      vehicles: Array.isArray(parsed.vehicles) && parsed.vehicles.length ? parsed.vehicles : defaultVehicles(),
      records: Array.isArray(parsed.records) ? parsed.records : [],
    };
    await this.saveSettings();
    for (const r of this.data.records) {
      await this.saveRecord(r);
    }
  }
}
