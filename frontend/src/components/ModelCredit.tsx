import type { ModelCreditInfo } from '../data/organs'

interface ModelCreditProps {
  credit: ModelCreditInfo
}

/** Show the attribution line for a 3D model. */
function ModelCredit({ credit }: ModelCreditProps) {
  return (
    <p className="credit">
      Model{' '}
      <a href={credit.sourceUrl} target="_blank" rel="noreferrer">
        "{credit.title}"
      </a>{' '}
      by {credit.author} ({credit.source}),{' '}
      <a href={credit.licenseUrl} target="_blank" rel="noreferrer">
        {credit.license}
      </a>
    </p>
  )
}

export default ModelCredit
