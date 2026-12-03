// This file listens for keyboard events on the browser window and sends them
// to the React app as logical arcade inputs. It also manages the three-second
// hold for the menu key. The rest of the app does not need to register browser
// keyboard listeners or inspect raw key names.

import { useEffect, useRef } from 'react'
import { keyboardToLogicalInput, type LogicalInput } from '../input/keyboardAdapter'

export function useArcadeInput(
  onInput: (input: LogicalInput) => void,
  onMenuHold: () => void,
  menuHoldEnabled: boolean,
) {
  const menuTimer = useRef<number | null>(null)
  const onInputRef = useRef(onInput)
  const onMenuHoldRef = useRef(onMenuHold)
  const menuHoldEnabledRef = useRef(menuHoldEnabled)

  useEffect(() => {
    onInputRef.current = onInput
    onMenuHoldRef.current = onMenuHold
    menuHoldEnabledRef.current = menuHoldEnabled
  })

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      const input = keyboardToLogicalInput(event)
      if (!input) return

      if (input === 'menu') {
        if (menuHoldEnabledRef.current) {
          if (menuTimer.current !== null) {
            window.clearTimeout(menuTimer.current)
          }
          menuTimer.current = window.setTimeout(() => {
            onMenuHoldRef.current()
            menuTimer.current = null
          }, 3000)
        }
        return
      }

      onInputRef.current(input)
    }

    const handleKeyUp = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === 'm' && menuTimer.current !== null) {
        window.clearTimeout(menuTimer.current)
        menuTimer.current = null
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
      if (menuTimer.current !== null) window.clearTimeout(menuTimer.current)
    }
  }, [])
}
