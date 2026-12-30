import { useEffect } from 'react'

export function usePageTitle(title, description) {
  useEffect(() => {
    document.title = title
      ? `${title} | PlantID`
      : 'PlantID — AI-Powered Medicinal Plant Identification'

    if (description) {
      const meta = document.querySelector('meta[name="description"]')
      if (meta) {
        meta.setAttribute('content', description)
      }
    }
  }, [title, description])
}
