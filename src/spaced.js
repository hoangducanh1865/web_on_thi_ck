// Spaced review: a question answered wrong comes back after steps[0] days, then after each
// next gap while it is answered right on time, and leaves the schedule after the last one.
const DAY = 86400000;

// Number of the local calendar day, so "tomorrow" starts at midnight and not 24 hours later.
export function dayNumber(ms) {
  const d = new Date(ms);
  return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / DAY);
}

export function reschedule(schedule, items, today, steps) {
  const next = { ...schedule };
  for (const { id, correct } of items) {
    const entry = next[id];
    if (correct === false) next[id] = { step: 0, day: today + steps[0] };
    // Right before the due day proves little, so it changes nothing.
    if (correct === true && entry && entry.day <= today) {
      const step = entry.step + 1;
      if (step < steps.length) next[id] = { step, day: today + steps[step] };
      else delete next[id];
    }
  }
  return next;
}

export const dueIds = (schedule, today) => Object.keys(schedule).filter((id) => schedule[id].day <= today);
