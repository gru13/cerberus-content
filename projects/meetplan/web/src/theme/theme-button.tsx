/** Intent: Offer the switch between the dark and the light theme. */

import { MoonIcon, SunIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import { useTheme } from "@/theme/use-theme"

/** A button with a sun in the dark theme and a moon in the light theme. */
export function ThemeButton(): React.JSX.Element {
  const { dark, toggle } = useTheme()
  const label = dark ? "Switch to light theme" : "Switch to dark theme"
  return (
    <Button
      variant="outline"
      size="icon"
      className={FOCUS}
      aria-label={label}
      title={label}
      onClick={toggle}
    >
      {dark ? <SunIcon aria-hidden="true" /> : <MoonIcon aria-hidden="true" />}
    </Button>
  )
}
