// Rules of thumb shown to users (D-40, O-32). Paraphrased, not copied, from the sources named; each says
// whether research backs it (the model then uses the research version) or it is field experience
// (a candidate rule, tested before the model uses it: D-36, D-39).
// Source keys: ASG = Avalanche Safety in Greece (docs/sources/avalanche-safety-greece.md); EAWS = European
// Avalanche Warning Services. Mechanism / assumption IDs point into the docs.
// Copyright (C) 2026 the Rucksack contributors. Texts CC BY 4.0, code AGPL-3.0-or-later, see LICENSE.

export const FIELD_RULES = [
  {
    id: 'new-snow', icon: 'snow', source: 'ASG', refs: 'M5',
    title: ['Νέο χιόνι', 'New snow'],
    text: ['Περίπου 30 εκ. νέου χιονιού ανεβάζουν τον κίνδυνο. Πάνω από 50 εκ. μέσα σε 12 ώρες είναι σοβαρό σημάδι κινδύνου.',
      'About 30 cm of new snow raises the danger. More than 50 cm within 12 hours is a serious warning sign.'],
    basis: 'science',
    model: ['Το μοντέλο χρησιμοποιεί τα όρια νέου χιονιού της ελβετικής έρευνας (Schweizer et al. 2021).',
      'The model uses the new-snow amounts from Swiss research (Schweizer et al. 2021).'],
  },
  {
    id: 'wind', icon: 'wind', source: 'ASG', refs: 'M4',
    title: ['Άνεμος', 'Wind'],
    text: ['Ο άνεμος κατά τη χιονόπτωση ή 1–3 ημέρες μετά φορτώνει τις υπήνεμες πλαγιές. Ακόμα και 10 εκ. χιονιού μπορούν να σχηματίσουν βαθιά συσσώρευση.',
      'Wind during the snowfall or 1–3 days after loads the slopes downwind. Even 10 cm of snow can build deep drifts.'],
    basis: 'science',
    model: ['Το μοντέλο υπολογίζει πότε ο άνεμος μπορεί να μεταφέρει χιόνι (κατώφλι Li & Pomeroy 1997) και ποιες πλαγιές φορτώνονται.',
      'The model works out when the wind can move snow (Li & Pomeroy 1997 threshold) and which slopes it loads.'],
  },
  {
    id: 'warming', icon: 'thermo', source: 'ASG', refs: 'M3, M14',
    title: ['Θερμοκρασία και βροχή', 'Warming and rain'],
    text: ['Απότομη άνοδος της θερμοκρασίας ή βροχή μετά από χιονόπτωση αποσταθεροποιεί το χιόνι: πρώτα στις ηλιόλουστες πλαγιές και χειρότερα όσο προχωρά η μέρα. Τελειώστε νωρίς.',
      'A sharp rise in temperature, or rain after a snowfall, destabilises the snow: sunny slopes first, and worse as the day goes on. Finish early.'],
    basis: 'science',
    model: ['Το μοντέλο ελέγχει το νερό μέσα στα επάνω στρώματα του χιονιού (SNOWPACK).',
      'The model checks the liquid water in the top snow layers (SNOWPACK).'],
  },
  {
    id: 'slope', icon: 'slope', source: 'ASG · EAWS', refs: 'M9',
    title: ['Κλίση', 'Slope angle'],
    text: ['Από περίπου 30° και πάνω μια πλαγιά μπορεί να φύγει με το βάρος σας, ακόμα και από απόσταση. Όταν ο κίνδυνος είναι αυξημένος ή υπάρχουν παγίδες εδάφους, μείνετε κάτω από 27–28°.',
      'From about 30°, a slope can release under your weight, even from a distance. When the danger is raised or there are terrain traps, stay below 27–28°.'],
    basis: 'science',
    model: ['Η κλίση έρχεται από το ψηφιακό μοντέλο εδάφους· το φίλτρο εδάφους δείχνει τις πλαγιές πάνω από το όριο που διαλέγετε.',
      'Slope angle comes from the terrain model; the terrain filter shows the slopes above the angle you choose.'],
  },
  {
    id: 'crust', icon: 'pit', source: 'ASG', refs: 'M1 · A-26',
    title: ['Χιόνι πάνω σε κρούστα πάγου', 'Snow on an ice crust'],
    text: ['Νέο ή μεταφερμένο χιόνι πάνω σε κρούστα πάγου δένει άσχημα, ειδικά όσο κάνει κρύο. Μικρές κατολισθήσεις πάνω στον πάγο μπορούν να ρίξουν και να παρασύρουν.',
      'New or wind-blown snow on an ice crust bonds poorly, especially while it stays cold. Small slides on the ice can knock you over and carry you.'],
    basis: 'empirical',
    model: ['Ελέγχεται ακόμα: το μοντέλο βρίσκει τέτοιες κρούστες, αλλά ο κανόνας περιμένει δοκιμή και έγκριση από ειδικούς.',
      'Still being tested: the model finds such crusts, but the rule waits for its test and the experts\' approval.'],
  },
  {
    id: 'weak-layer', icon: 'alert', source: 'ASG · EAWS', refs: 'M6, M7 · A-22',
    title: ['Ασθενή στρώματα', 'Weak layers'],
    text: ['Ένα ασθενές στρώμα κρατά μέρες ή εβδομάδες, συχνά σε βόρειες πλαγιές και εκεί που το χιόνι είναι λεπτό. Ένας υπόκωφος ήχος («whumpf») ή ρωγμές που τρέχουν είναι καθαρό σημάδι.',
      'A weak layer can last days or weeks, often on north slopes and where the snow is thin. A hollow "whumpf" or cracks shooting out are clear signs.'],
    basis: 'science',
    model: ['Το μοντέλο αναζητά κόκκους που κρατούν ασθένεια σε όλο το προφίλ του χιονιού, με το ελβετικό μοντέλο αστάθειας (Mayer et al. 2022).',
      'The model searches the whole snow profile for persistent grains, with the Swiss instability model (Mayer et al. 2022).'],
  },
  {
    id: 'durations', icon: 'clock', source: 'ASG · EAWS', refs: 'EAWS-AP',
    title: ['Πόσο κρατά ο κίνδυνος', 'How long the danger lasts'],
    text: ['Νέο χιόνι και συσσωρεύσεις ανέμου: συνήθως 1–3 ημέρες. Ασθενή στρώματα: ημέρες έως εβδομάδες. Υγρό χιόνι: αλλάζει μέσα στη μέρα.',
      'New snow and wind drifts: usually 1–3 days. Weak layers: days to weeks. Wet snow: changes through the day.'],
    basis: 'science',
    model: ['Ακολουθεί τα προβλήματα χιονοστιβάδας της EAWS.',
      'Follows the EAWS avalanche problems.'],
  },
  {
    id: 'ice', icon: 'alert', source: 'ASG', refs: '',
    title: ['Πάγος και πτώσεις', 'Ice and falls'],
    text: ['Στον σκληρό πάγο μια μικρή κατολίσθηση ή ένα γλίστρημα μπορεί να γίνει μεγάλη πτώση, και η διάσωση στην Ελλάδα αργεί. Κραμπόν, πιολέ και γνώση αυτοσυγκράτησης.',
      'On hard ice a small slide or a slip can become a long fall, and rescue in Greece takes time. Crampons, an ice axe and knowing how to self-arrest.'],
    basis: 'empirical',
    model: ['Δεν είναι πρόβλημα χιονοστιβάδας· θα εμφανίζεται ως ξεχωριστή προειδοποίηση για παγωμένες επιφάνειες.',
      'Not an avalanche problem; it will appear as a separate warning about icy surfaces.'],
  },
]
