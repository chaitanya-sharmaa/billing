/**
 * Firebase Cloud Sync Configuration for project `billing-8d187`.
 * Note: Firebase web config values are public identifiers; data access is secured
 * by Firebase Auth + Firestore security rules (see web/firestore.rules).
 */
export const FIREBASE_CONFIG = {
  apiKey: "AIzaSyA60EOgvWrJ-i8TsltcDiU-9kFKGZyES34",
  authDomain: "billing-8d187.firebaseapp.com",
  projectId: "billing-8d187",
  storageBucket: "billing-8d187.firebasestorage.app",
  messagingSenderId: "172161509768",
  appId: "1:172161509768:web:fb11c1ab2e5d46ddff723d",
  measurementId: "G-XRJ0S8SD9P",
};

export function isFirebaseConfigured() {
  return Boolean(FIREBASE_CONFIG.apiKey && FIREBASE_CONFIG.projectId);
}
