// This file translates browser KeyboardEvent values into the application's
// hardware-independent logical input names. Keeping this mapping here means
// the rest of the UI can use values such as "b1" instead of knowing raw keys.

export type LogicalInput =
  | 'menu'
  | 'b1'
  | 'b2'
  | 'b3'
  | 'b4'
  | 'up'
  | 'down'
  | 'left'
  | 'right'

export function keyboardToLogicalInput(event: KeyboardEvent): LogicalInput | null {
  if (event.repeat) return null

  switch (event.key.toLowerCase()) {
    case 'm':
      return 'menu'
    case '1':
      return 'b1'
    case '2':
      return 'b2'
    case '3':
      return 'b3'
    case '4':
      return 'b4'
    case 'arrowup':
      return 'up'
    case 'arrowdown':
      return 'down'
    case 'arrowleft':
      return 'left'
    case 'arrowright':
      return 'right'
    default:
      return null
  }
}
