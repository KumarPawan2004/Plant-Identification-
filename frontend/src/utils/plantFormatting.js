const VERIFIED_DISPLAY_NAMES = {
  Aloevera: 'Aloe Vera',
  Amla: 'Amla',
  Amruta_Balli: 'Amruta Balli',
  Apple: 'Apple',
  Arali: 'Arali',
  Arjun: 'Arjun',
  Ashoka: 'Ashoka',
  Ashwagandha: 'Ashwagandha',
  Avacado: 'Avocado',
  Bamboo: 'Bamboo',
  Basale: 'Basale',
  Betel: 'Betel',
  Betel_Nut: 'Betel Nut',
  Blueberry: 'Blueberry',
  Brahmi: 'Brahmi',
  Castor: 'Castor',
  Cherry: 'Cherry',
  Chinar: 'Chinar',
  Corn: 'Corn',
  Curry_Leaf: 'Curry Leaf',
  Doddapatre: 'Doddapatre',
  Ekka: 'Ekka',
  Ganike: 'Ganike',
  Gauva: 'Guava',
  Geranium: 'Geranium',
  Grape: 'Grape',
  Henna: 'Henna',
  Hibiscus: 'Hibiscus',
  Honge: 'Honge',
  Insulin: 'Insulin Plant',
  Jamun: 'Jamun',
  Jasmine: 'Jasmine',
  Jatropha: 'Jatropha',
  Lemon: 'Lemon',
  Lemon_grass: 'Lemon Grass',
  Mango: 'Mango',
  Mint: 'Mint',
  Nagadali: 'Nagadali',
  Neem: 'Neem',
  Nithyapushpa: 'Nithyapushpa',
  Nooni: 'Noni',
  Pappaya: 'Papaya',
  Peach: 'Peach',
  Pepper: 'Pepper',
  'Pepper bell': 'Bell Pepper',
  Pomegranate: 'Pomegranate',
  Potato: 'Potato',
  Raktachandini: 'Raktachandini',
  Raspberry: 'Raspberry',
  Rose: 'Rose',
  Sapota: 'Sapota',
  Soybean: 'Soybean',
  Tulasi: 'Tulasi',
  Wood_sorel: 'Wood Sorel',
}

export function formatClassLabel(className) {
  if (!className) return 'Unknown Plant'
  if (VERIFIED_DISPLAY_NAMES[className]) {
    return VERIFIED_DISPLAY_NAMES[className]
  }
  return className.replace(/_/g, ' ')
}

export function getPlantDisplayTitle(plant) {
  if (!plant) return 'Unknown Plant'
  if (plant.common_name && plant.common_name.trim()) {
    return plant.common_name.trim()
  }
  return formatClassLabel(plant.class_name)
}

export function formatBotanicalField(value, fallback = 'Information not yet available.') {
  if (value === null || value === undefined) return fallback
  const trimmed = String(value).trim()
  return trimmed.length > 0 ? trimmed : fallback
}

export function isFieldAvailable(value) {
  return value !== null && value !== undefined && String(value).trim().length > 0
}
