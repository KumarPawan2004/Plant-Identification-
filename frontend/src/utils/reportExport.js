import { SAFETY_NOTICE_TEXT } from './confidence'
import { formatBotanicalField, formatClassLabel } from './plantFormatting'

export function buildPredictionSummaryText(result) {
  if (!result) return ''
  const info = result.plant_information || {}
  const lines = [
    'PlantID — AI Plant Identification Report',
    '==================================================',
    `Generated: ${new Date().toISOString()}`,
    `Model Version: ${result.model_version || 'model_4_v4_enhanced_cnn'}`,
    `Supported Plant Match: ${result.is_supported_plant === false ? `NO (${result.rejection_reason || 'out_of_distribution'})` : 'YES'}`,
    `Predicted Class: ${result.predicted_plant} (${formatClassLabel(result.predicted_plant)})`,
    `Model Confidence: ${Number(result.confidence).toFixed(2)}%`,
    '',
    'Top 3 Candidate Predictions:',
    ...(result.top_predictions || []).map(
      (item, idx) =>
        `  ${idx + 1}. ${item.plant_name} (${formatClassLabel(item.plant_name)}) — ${Number(item.confidence).toFixed(2)}%`
    ),
    '',
    'Botanical Information (Supabase Record):',
    `  Common Name: ${formatBotanicalField(info.common_name)}`,
    `  Scientific Name: ${formatBotanicalField(info.scientific_name)}`,
    `  Family: ${formatBotanicalField(info.family)}`,
    `  Description: ${formatBotanicalField(info.description)}`,
    `  Traditional Uses: ${formatBotanicalField(info.traditional_uses)}`,
    `  Medicinal Uses: ${formatBotanicalField(info.medicinal_uses)}`,
    `  Plant Parts Used: ${formatBotanicalField(info.plant_parts_used)}`,
    `  Habitat: ${formatBotanicalField(info.habitat)}`,
    `  Precautions: ${formatBotanicalField(info.precautions)}`,
    `  Toxicity: ${formatBotanicalField(info.toxicity)}`,
    `  Reference URL: ${formatBotanicalField(info.reference_url, 'Not available')}`,
    '',
    'IMPORTANT SAFETY NOTICE:',
    result.warning || SAFETY_NOTICE_TEXT,
    `Note: The model is a closed-set classifier covering ${result.total_classes || 'the configured'} plant classes. Confidence is a model score, not a guarantee of correctness.`,
  ]

  return lines.join('\n')
}

export function downloadPredictionReport(result) {
  const text = buildPredictionSummaryText(result)
  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const safeName = (result?.predicted_plant || 'plant').replace(/[^a-zA-Z0-9_-]/g, '_')
  const link = document.createElement('a')
  link.href = url
  link.download = `PlantID_${safeName}_Report.txt`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
