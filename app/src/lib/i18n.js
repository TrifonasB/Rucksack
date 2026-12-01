// Greek and English labels (O-07). EAWS terms in both.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { ref } from 'vue'

function stored() {
  try { return localStorage.getItem('lang') } catch { return null }
}
export const lang = ref(stored() || 'el')
export function setLang(l) {
  lang.value = l
  try { localStorage.setItem('lang', l) } catch { /* private mode */ }
  document.documentElement.lang = l
}

const T = {
  appTitle: ['Παρατηρήσεις χιονιού', 'Snow observations'],
  newHere: ['Νέα παρατήρηση εδώ', 'New observation here'],
  newHereHint: ['Παίρνει θέση και ώρα. Φωτογραφίες, βίντεο ή φωνή — τα υπόλοιπα μετά.', 'Takes position and time. Photos, video or voice — details later.'],
  newLater: ['Παρατήρηση από χάρτη', 'Observation from the map'],
  newLaterHint: ['Για κάτι που είδατε νωρίτερα.', 'For something you saw earlier.'],
  drafts: ['Πρόχειρα στο κινητό', 'Drafts on this phone'],
  noDrafts: ['Κανένα πρόχειρο.', 'No drafts.'],
  sent: ['Στάλθηκε', 'Sent'],
  draft: ['Πρόχειρο', 'Draft'],
  account: ['Λογαριασμός', 'Account'],
  signIn: ['Σύνδεση με Google', 'Sign in with Google'],
  signOut: ['Αποσύνδεση', 'Sign out'],
  signInWhy: ['Η σύνδεση χρειάζεται μόνο για την αποστολή. Τα πρόχειρα μένουν στο κινητό.', 'Sign-in is needed only to send. Drafts stay on the phone.'],
  nickname: ['Ψευδώνυμο (δημόσιο)', 'Nickname (public)'],
  save: ['Αποθήκευση', 'Save'],
  saved: ['Αποθηκεύτηκε', 'Saved'],
  back: ['Πίσω', 'Back'],
  done: ['Τέλος — συνέχεια αργότερα', 'Done — finish later'],
  photo: ['Φωτογραφία', 'Photo'],
  video: ['Βίντεο', 'Video'],
  voice: ['Φωνή', 'Voice'],
  stop: ['Διακοπή', 'Stop'],
  recording: ['Ηχογράφηση…', 'Recording…'],
  gpsWaiting: ['Αναζήτηση GPS…', 'Finding GPS…'],
  gpsFix: ['Θέση', 'Position'],
  gpsError: ['Χωρίς GPS — διαλέξτε θέση στον χάρτη μετά.', 'No GPS — pick the position on the map later.'],
  accuracy: ['ακρίβεια', 'accuracy'],
  media: ['Αρχεία', 'Media'],
  mediaPending: ['Οι φωτογραφίες, τα βίντεο και η φωνή μένουν στο κινητό· η αποστολή τους έρχεται σύντομα.', 'Photos, video and voice stay on the phone for now; uploading them comes soon.'],
  where: ['Πού', 'Where'],
  tapMap: ['Πατήστε στον χάρτη για μεγέθυνση, μετά πατήστε το σημείο ή σύρετε την πινέζα.', 'Tap the map to zoom in, then tap the spot or drag the pin.'],
  when: ['Πότε', 'When'],
  signs: ['Σημάδια αστάθειας', 'Signs of instability'],
  whumpf: ['Υπόκωφος ήχος (whumpf)', 'Whumpf'],
  cracks: ['Ρωγμές', 'Shooting cracks'],
  recent_avalanches: ['Πρόσφατες χιονοστιβάδες', 'Recent avalanches'],
  none: ['Κανένα', 'None'],
  newSnow: ['Νέο χιόνι (εκ.)', 'New snow (cm)'],
  surface: ['Επιφάνεια', 'Surface'],
  powder: ['Φρέσκο / πούδρα', 'Powder'],
  wind_affected: ['Ανεμοπαγωμένο', 'Wind-affected'],
  crust: ['Κρούστα', 'Crust'],
  wet: ['Υγρό', 'Wet'],
  ice: ['Πάγος', 'Ice'],
  sastrugi: ['Σαστρούγκι', 'Sastrugi'],
  other: ['Άλλο', 'Other'],
  windTransport: ['Μεταφορά χιονιού από αέρα', 'Snow blowing in the wind'],
  yes: ['Ναι', 'Yes'],
  no: ['Όχι', 'No'],
  notes: ['Σημειώσεις', 'Notes'],
  details: ['Λεπτομέρειες (αυτόματα — διορθώστε αν χρειάζεται)', 'Details (automatic — correct if needed)'],
  elevation: ['Υψόμετρο (μ)', 'Elevation (m)'],
  slope: ['Κλίση (°)', 'Slope (°)'],
  aspect: ['Προσανατολισμός (°)', 'Aspect (°)'],
  auto: ['αυτόματο', 'automatic'],
  autoFailed: ['Χωρίς σήμα: οι αυτόματες τιμές θα υπολογιστούν αργότερα.', 'No signal: automatic values will be computed later.'],
  blur: ['Δημόσια θέση στρογγυλεμένη (~1 χλμ.)', 'Public position rounded (~1 km)'],
  pitSoon: ['Η φόρμα χιονοτομής έρχεται σύντομα. Μέχρι τότε: βίντεο της τομής με περιγραφή.', 'The snow-pit form is coming soon. Until then: a video of the pit with spoken description.'],
  send: ['Αποστολή', 'Send'],
  sending: ['Αποστολή…', 'Sending…'],
  needSignIn: ['Συνδεθείτε για αποστολή.', 'Sign in to send.'],
  needLocation: ['Λείπει η θέση.', 'The position is missing.'],
  sentOk: ['Στάλθηκε. Θα εμφανιστεί μετά τον έλεγχο.', 'Sent. It appears after review.'],
  offline: ['Χωρίς σήμα. Αποθηκεύτηκε — στείλτε αργότερα.', 'No signal. Saved — send later.'],
  deleteDraft: ['Διαγραφή', 'Delete'],
  confirmDelete: ['Πατήστε ξανά για διαγραφή', 'Tap again to delete'],
  unverified: ['Μη επαληθευμένη αναφορά πεδίου — όχι δελτίο.', 'Unverified field report — not a bulletin.'],
  safety: ['Σκάβετε τομές σε ασφαλείς, αντιπροσωπευτικές πλαγιές — ποτέ σε πεδίο χιονοστιβάδας.', 'Dig pits on safe, representative slopes — never in avalanche terrain.'],
}

export function t(key) {
  const row = T[key]
  if (!row) return key
  return row[lang.value === 'en' ? 1 : 0]
}
