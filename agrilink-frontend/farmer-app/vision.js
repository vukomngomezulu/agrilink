/* AgriLink farmer app — photo analysis (runs in the browser).
   1. Quality: MobileNet transfer-learning head (nearest-centroid on synthetic exemplars),
      falling back to a colour/brightness heuristic if the model can't load (offline).
   2. Recognition: pretrained ImageNet labels mapped onto AgriLink's categories.
   Both only ever SUGGEST — the farmer's own input is what gets saved. */
'use strict';
let mlModel = null, mlGoodCentroid = null, mlPoorCentroid = null, mlReady = false, mlLoading = false;

function makeSyntheticSample(isGood) {
  const c = document.createElement('canvas');
  c.width = 96; c.height = 96;
  const ctx = c.getContext('2d');
  if (isGood) {
    const hue = 90 + Math.random() * 40;
    ctx.fillStyle = `hsl(${hue}, 70%, 45%)`;
    ctx.fillRect(0, 0, 96, 96);
    const d = ctx.getImageData(0, 0, 96, 96);
    for (let i = 0; i < d.data.length; i += 4) {
      const n = (Math.random() - 0.5) * 20;
      d.data[i] += n; d.data[i+1] += n; d.data[i+2] += n;
    }
    ctx.putImageData(d, 0, 0);
  } else {
    ctx.fillStyle = `hsl(${30 + Math.random() * 30}, 15%, 32%)`;
    ctx.fillRect(0, 0, 96, 96);
    for (let i = 0; i < 15; i++) {
      ctx.fillStyle = `hsla(${Math.random() * 40}, 10%, ${15 + Math.random() * 20}%, 0.6)`;
      ctx.beginPath();
      ctx.arc(Math.random() * 96, Math.random() * 96, 8 + Math.random() * 15, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  return c;
}

async function embeddingFor(canvasEl) {
  const t = mlModel.infer(canvasEl, true); // true = return embedding, not ImageNet classes
  const arr = await t.data();
  t.dispose();
  return Array.from(arr);
}
function averageVectors(vecs) {
  const out = new Array(vecs[0].length).fill(0);
  vecs.forEach(v => v.forEach((val, i) => out[i] += val));
  return out.map(v => v / vecs.length);
}
function cosineSim(a, b) {
  let dot = 0, na = 0, nb = 0;
  for (let i = 0; i < a.length; i++) { dot += a[i]*b[i]; na += a[i]*a[i]; nb += b[i]*b[i]; }
  return dot / (Math.sqrt(na) * Math.sqrt(nb) + 1e-8);
}

async function initMLClassifier() {
  if (mlLoading || mlReady) return;
  mlLoading = true;
  try {
    mlModel = await mobilenet.load({ version: 2, alpha: 0.5 }); // small/fast variant
    const goodSamples = [], poorSamples = [];
    for (let i = 0; i < 6; i++) goodSamples.push(await embeddingFor(makeSyntheticSample(true)));
    for (let i = 0; i < 6; i++) poorSamples.push(await embeddingFor(makeSyntheticSample(false)));
    mlGoodCentroid = averageVectors(goodSamples);
    mlPoorCentroid = averageVectors(poorSamples);
    mlReady = true;
  } catch (e) {
    console.warn('ML classifier unavailable, will fall back to pixel heuristic:', e.message);
    mlReady = false;
  } finally {
    mlLoading = false;
  }
}
// Kick off loading as soon as the script runs - it's ready by the time a farmer uploads a photo

const IMAGENET_TO_AGRILINK = {
  // --- Fruit ---
  'banana': { category: 'Fruits', name: 'Bananas' },
  'orange': { category: 'Fruits', name: 'Oranges' },
  'lemon': { category: 'Fruits', name: 'Lemons' },
  'pineapple, ananas': { category: 'Fruits', name: 'Pineapple' },
  'strawberry': { category: 'Fruits', name: 'Strawberries' },
  'fig': { category: 'Fruits', name: 'Figs' },
  'pomegranate': { category: 'Fruits', name: 'Pomegranate' },
  'Granny Smith': { category: 'Fruits', name: 'Apples' },
  'custard apple': { category: 'Fruits', name: 'Custard Apple' },
  'jackfruit, jak, jack': { category: 'Fruits', name: 'Jackfruit' },
  // --- Fruiting vegetables (AgriLink files these under Fruit) ---
  'bell pepper': { category: 'Vegetables', name: 'Peppers' },
  'cucumber, cuke': { category: 'Vegetables', name: 'Cucumbers' },
  'zucchini, courgette': { category: 'Vegetables', name: 'Baby Marrow' },
  'corn': { category: 'Vegetables', name: 'Maize (Green Mealies)' },
  'ear, spike, capitulum': { category: 'Vegetables', name: 'Maize (Green Mealies)' },
  // --- Leafy greens ---
  'head cabbage': { category: 'Vegetables', name: 'Cabbage' },
  'broccoli': { category: 'Vegetables', name: 'Broccoli' },
  'cauliflower': { category: 'Vegetables', name: 'Cauliflower' },
  'artichoke, globe artichoke': { category: 'Vegetables', name: 'Artichoke' },
  // --- Root vegetables ---
  'butternut squash': { category: 'Vegetables', name: 'Butternut Squash' },
  'acorn squash': { category: 'Vegetables', name: 'Butternut Squash' },
  'spaghetti squash': { category: 'Vegetables', name: 'Butternut Squash' },
  'mushroom': { category: 'Vegetables', name: 'Mushrooms' },
  // --- Livestock ---
  'ox': { category: 'Livestock', livestock_type: 'Cattle' },
  'water buffalo, water ox, Asiatic buffalo, Bubalus bubalis': { category: 'Livestock', livestock_type: 'Cattle' },
  'bison': { category: 'Livestock', livestock_type: 'Cattle' },
  'hog, pig, grunter, squealer, Sus scrofa': { category: 'Livestock', livestock_type: 'Pigs' },
  'wild boar, boar, Sus scrofa': { category: 'Livestock', livestock_type: 'Pigs' },
  'hen': { category: 'Livestock', livestock_type: 'Chickens' },
  'cock': { category: 'Livestock', livestock_type: 'Chickens' },
  'sorrel': { category: 'Livestock', livestock_type: 'Horses' },
  // Sheep/goat-like animals: recognised as livestock, but not a type AgriLink lists.
  'ram, tup': { category: 'Livestock', livestock_type: null, label: 'a sheep or goat' },
  'ibex, Capra ibex': { category: 'Livestock', livestock_type: null, label: 'a goat' },
  'bighorn': { category: 'Livestock', livestock_type: null, label: 'a sheep' },
};

async function recogniseProduce(canvasEl) {
  if (!mlReady || !mlModel) return null;
  try {
    const preds = await mlModel.classify(canvasEl, 5);
    for (const p of preds) {
      // ImageNet labels are comma-separated synonym lists; try full label then
      // each synonym, so 'cucumber, cuke' matches a 'cucumber' key too.
      const candidates = [p.className, ...p.className.split(',').map(s => s.trim())];
      for (const c of candidates) {
        const hit = IMAGENET_TO_AGRILINK[c] || IMAGENET_TO_AGRILINK[p.className];
        if (hit) return { ...hit, confidence: p.probability, rawLabel: p.className };
      }
    }
    return { unrecognised: true, topGuess: preds[0] ? preds[0].className : null };
  } catch (e) {
    return null;
  }
}

function pixelHeuristicScore(canvas) {
  const ctx = canvas.getContext('2d');
  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
  let satSum = 0, brightSum = 0, n = 0;
  const brightVals = [];
  for (let i = 0; i < imageData.length; i += 4) {
    const r = imageData[i], g = imageData[i+1], b = imageData[i+2];
    const max = Math.max(r,g,b), min = Math.min(r,g,b);
    const sat = max === 0 ? 0 : (max - min) / max;
    const bright = (r + g + b) / 3;
    satSum += sat; brightSum += bright; brightVals.push(bright);
    n++;
  }
  const avgSat = satSum / n;
  const avgBright = brightSum / n;
  const variance = brightVals.reduce((s,v) => s + Math.pow(v - avgBright, 2), 0) / n;
  const stdDev = Math.sqrt(variance);
  const satScore = Math.max(0, Math.min(1, avgSat));
  const brightScore = Math.max(0, Math.min(1, 1 - Math.abs(avgBright - 160) / 160));
  const blemishPenalty = Math.max(0, Math.min(1, stdDev / 80));
  const rawScore = (0.5 * satScore + 0.5 * brightScore) * (1 - 0.3 * blemishPenalty);
  return Math.round(Math.max(0, Math.min(100, rawScore * 100)));
}

/* Read an image file -> 96px thumbnail (data URL) + quality score + which method produced it. */
function analysePhoto(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Could not read that file'));
    reader.onload = e => {
      const img = new Image();
      img.onerror = () => reject(new Error('That file is not a usable image'));
      img.onload = async () => {
        const canvas = document.createElement('canvas'); canvas.width = 96; canvas.height = 96;
        canvas.getContext('2d').drawImage(img, 0, 0, 96, 96);
        const dataUrl = canvas.toDataURL('image/jpeg', 0.6);
        let quality, method;
        if (mlReady) {
          try {
            const emb = await embeddingFor(canvas);
            const eG = Math.exp(cosineSim(emb, mlGoodCentroid) * 10), eP = Math.exp(cosineSim(emb, mlPoorCentroid) * 10);
            quality = Math.round(100 * eG / (eG + eP)); method = 'ml';
          } catch (err) { quality = pixelHeuristicScore(canvas); method = 'fallback'; }
        } else { quality = pixelHeuristicScore(canvas); method = mlLoading ? 'loading' : 'fallback'; }
        resolve({ dataUrl, canvas, quality, method });
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
  });
}

/* ------------------------------------------------------------------------
   v0.8 - does the photo show what is being listed?
   Uses MobileNet's top-5 ImageNet guesses, grouped (imagenet_groups.js) into
   animals / produce / other, plus the item mapping above. Returns
     { status: 'match' | 'mismatch' | 'unconfirmed' | 'unavailable', message }
   'mismatch' blocks the listing (the API refuses it too); 'unconfirmed' and
   'unavailable' let the farmer continue after confirming the photo is right.
   It is a guide, not proof: ImageNet has no class for many local crops.  */
async function topGuesses(canvasEl) {
  if (!mlReady || !mlModel) return null;
  try { return await mlModel.classify(canvasEl, 5); } catch (e) { return null; }
}
const _short = c => c.split(',')[0];
function _hit(preds) {
  for (const p of preds) {
    const cands = [p.className, ...p.className.split(',').map(x => x.trim())];
    for (const c of cands) { const h = IMAGENET_TO_AGRILINK[c]; if (h) return { ...h, confidence: p.probability, rawLabel: p.className }; }
  }
  return null;
}
function checkAlignment(preds, listing) {
  // listing: { category: 'Vegetables'|'Fruits'|'Seeds'|'Livestock', name, livestock_type }
  if (!preds || !preds.length) return { status: 'unavailable', message: 'The photo check could not run (no internet for the model). Make sure the photo shows the item you are listing.' };
  let animal = 0, produce = 0, other = 0;
  preds.forEach(p => { if (IMAGENET_ANIMALS.has(p.className)) animal += p.probability; else if (IMAGENET_PRODUCE.has(p.className)) produce += p.probability; else other += p.probability; });
  const top = preds[0], topName = _short(top.className), hit = _hit(preds);
  const what = listing.category === 'Livestock' ? (listing.livestock_type || 'livestock') : (listing.name || listing.category.toLowerCase());
  if (listing.category === 'Livestock') {
    if (produce >= 0.35 && produce > animal) return { status: 'mismatch', message: `This photo looks like produce (${topName}), not ${what}. Upload a photo of the animal.` };
    if (hit && hit.category === 'Livestock' && hit.confidence >= 0.3) {
      if (!hit.livestock_type) return { status: 'mismatch', message: `This looks like ${hit.label || 'a different animal'}, not ${what}. AgriLink lists cattle, pigs, chickens and horses.` };
      if (hit.livestock_type !== listing.livestock_type) return { status: 'mismatch', message: `This looks like ${hit.livestock_type.toLowerCase()}, but you are listing ${what}. Choose the right type or another photo.` };
      return { status: 'match', message: `Photo matches: looks like ${hit.livestock_type.toLowerCase()}.` };
    }
    if (animal < 0.1 && other >= 0.6) return { status: 'mismatch', message: `This photo doesn't look like an animal (it looks like ${topName}). Upload a photo of the ${what}.` };
    return { status: 'unconfirmed', message: `We couldn't confirm the photo shows ${what}. Please make sure it does.` };
  }
  // produce and seeds
  if (animal >= 0.35) return { status: 'mismatch', message: `This photo looks like an animal (${topName}), not ${what}. Upload a photo of the ${what}.` };
  if (hit && hit.category && hit.category !== 'Livestock' && listing.category !== 'Seeds') {
    if (hit.category !== listing.category && hit.confidence >= 0.5) return { status: 'mismatch', message: `This looks like ${hit.name} (${hit.category.toLowerCase()}), but you are listing ${what} under ${listing.category}.` };
    if (hit.name === listing.name) return { status: 'match', message: `Photo matches: looks like ${hit.name}.` };
    if (hit.confidence >= 0.6) return { status: 'unconfirmed', message: `This looks more like ${hit.name} than ${what}. Check it's the right photo.` };
  }
  if (hit && hit.name === listing.name) return { status: 'match', message: `Photo matches: looks like ${hit.name}.` };
  if (produce >= 0.3) return { status: 'unconfirmed', message: `Looks like fresh produce, but we couldn't confirm it is ${what}.` };
  return { status: 'unconfirmed', message: `We couldn't recognise ${what} in this photo (it looks like ${topName}). Make sure the photo shows the item.` };
}
