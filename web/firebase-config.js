/**
 * Free Firebase Cloud Sync Configuration (Google Spark Plan — $0/month, never pauses).
 *
 * HOW TO ENABLE CLOUD SYNC:
 * 1. Go to https://console.firebase.google.com -> Create Project (free Spark plan)
 * 2. Enable "Authentication" -> Sign-in method -> Email/Password
 * 3. Enable "Firestore Database" -> Create database -> paste rules from web/firestore.rules
 * 4. Project Settings -> Your Apps -> Web (</>) -> copy your firebaseConfig values below!
 *
 * Leave these blank if you want to use Local / Offline mode first.
 */
export const FIREBASE_CONFIG = {
  apiKey: "",
  authDomain: "",
  projectId: "",
  storageBucket: "",
  messagingSenderId: "",
  appId: "",
};

export function isFirebaseConfigured() {
  return Boolean(FIREBASE_CONFIG.apiKey && FIREBASE_CONFIG.projectId);
}
