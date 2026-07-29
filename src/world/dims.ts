/**
 * Every dimension of the house, in metres, in one place.
 * Origin sits at the centre of the glazed volume; +Z faces the valley view
 * (pool side), -Z is the arrival side.
 */
export const D = {
  // floating floor slab / deck
  deckX: 11.6,
  deckZ0: -6.4,
  deckZ1: 8.4,
  deckY: 3.6,
  slabBottom: 3.12,

  // glazed envelope
  glassX: 8,
  glassZ0: -4.4,
  glassZ1: 4.4,
  floorY: 3.62,
  ceilY: 6.8,
  glassTop: 6.72,

  // roof
  roofBottom: 6.86,
  roofTop: 7.26,
  roofX: 12.4,
  roofZ0: -7.2,
  roofZ1: 9.2,

  // closed corten sleeping volume
  bedX0: 2.2,
  bedX1: 8,

  // infinity pool
  poolX0: -8,
  poolX1: 1,
  poolZ0: 5.2,
  poolZ1: 8.2,
  waterY: 3.63,
  poolFloorY: 2.15,

  // glass sauna pavilion on the west deck
  saunaX0: -11.2,
  saunaX1: -8.6,
  saunaZ0: -1.3,
  saunaZ1: 1.3,
  saunaTop: 6.0,

  // arrival stair
  stairZTop: -6.4,
  stairZBottom: -11.6,
  stairHalfWidth: 0.9,
} as const;

/** True inside the graded clearing — nothing plants or scatters in here. */
export function insideClearing(x: number, z: number): boolean {
  return x > -19 && x < 19 && z > -17 && z < 16;
}
