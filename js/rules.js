// The sums, with nothing drawn here, so they can be tested.
export const VAN = 6500;
/** The makeover, in the order it happens. */
export const STEPS = [
  { id: 'paint', price: 420 }, { id: 'timber', price: 680 }, { id: 'bed', price: 890 }, { id: 'kitchen', price: 760 },
  { id: 'lights', price: 210 }, { id: 'camp', price: 130 }, { id: 'hide', price: 340 },
];
/** What one night in an ordinary hotel costs in each place. Invented, like everything else. */
export const PLACES = [{ id: 'lake', hotel: 1380 }, { id: 'snow', hotel: 1260 }, { id: 'city', hotel: 980 }];
export const PAINTS = { tangerine: '#d9622b', pine: '#2f5f4e', sky: '#4f8fb3', butter: '#dfa732', cherry: '#a02a2c', blush: '#cf8d7c', slate: '#46525c', sand: '#c4ab82' };
/** The top half. 'match' means the same as the body. */
export const TOPS = { cream: '#f1e6d2', charcoal: '#25292e', pine: '#2f5f4e', sky: '#4f8fb3', butter: '#dfa732', match: null };
/** What can be swapped, and what the van comes with. */
export const PARTS = { body: ['round', 'boxy'], roof: ['low', 'high'], wheels: ['steel', 'whitewall', 'chunky', 'mag'], load: ['cases', 'boards', 'canoe', 'none'] };
export const FABRICS = { teal: '#2f5d62', rust: '#a8452c', mustard: '#c28f2c', bottle: '#2f4a38', chalk: '#ddd3bf' };
export const clampStep = (n) => Math.max(0, Math.min(STEPS.length, Math.round(Number(n) || 0)));
/** Money spent once n steps are done, van included. */
export const spent = (n) => VAN + STEPS.slice(0, clampStep(n)).reduce((a, s) => a + s.price, 0);
export const TOTAL = spent(STEPS.length);
export const hotelPrice = (id) => PLACES.find((p) => p.id === id)?.hotel ?? 0;
/** Hotel money not spent, for a list of places slept in. */
export const saved = (nights) => nights.reduce((a, id) => a + hotelPrice(id), 0);
/** What the van still has to earn back. Never below nothing. */
export const left = (nights) => Math.max(0, TOTAL - saved(nights));
/** How many more nights in this place until the van has paid for itself. */
export const nightsLeft = (nights, id) => { const p = hotelPrice(id); return p ? Math.ceil(left(nights) / p) : 0; };
export const money = (n) => `¥${Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',')}`;
/** Read a saved visit, and ignore anything that does not make sense. */
export const tidy = (raw) => {
  const o = raw && typeof raw === 'object' ? raw : {}, ids = PLACES.map((p) => p.id);
  return { step: clampStep(o.step), paint: Object.hasOwn(PAINTS, o.paint) ? o.paint : 'tangerine', fabric: Object.hasOwn(FABRICS, o.fabric) ? o.fabric : 'teal', top: Object.hasOwn(TOPS, o.top) ? o.top : 'cream', ...Object.fromEntries(Object.entries(PARTS).map(([k, v]) => [k, v.includes(o[k]) ? o[k] : v[0]])), nights: Array.isArray(o.nights) ? o.nights.filter((n) => ids.includes(n)).slice(-60) : [] };
};
