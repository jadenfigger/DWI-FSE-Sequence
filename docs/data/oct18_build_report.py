"""Assemble reviewed Oct18 analysis fragments into the integrated results report."""
from pathlib import Path
import re

HERE=Path(__file__).parent
DOC=HERE.parent/'physical_scanner_experiments_2026-10-18.md'

def read(name):
    return (HERE/name).read_text(encoding='utf-8').replace('../figures/','figures/')

def main():
    rf=read('oct18_rf_drift.md')
    rf,drift=rf.split('## Test 13: same-RF opening/closing drift',1)
    cs=read('oct18_crosstalk_stress.md')
    cs,stress=cs.split('## T11/T12: stress limits',1)
    stress=stress.replace('Keep ETL16 for the pilot and assess ETL32 only after solving off-center quality.',
                          'Use ETL16 as the stress-control fallback and assess ETL32 only after solving off-center quality. The integrated animal pilot recommendation below separately compares ETL8 and ETL16.')
    stress=stress.replace('Start from ETL16/TE43/TR2000, 1.0-mm thickness and 2.8-mm pitch, with phase and ghost qualification addressed separately.',
                          'The stress-control baseline is ETL16/TE43/TR2000, 1.0-mm thickness and 2.8-mm pitch; its off-center slices still require phase and ghost qualification. See the integrated recommendation for the centered animal pilot.')
    timing=read('oct18_timing.md')
    # The timing analyst also enumerated a generic table, including shorter TRs.
    # Keep its raw evidence; use the selected two protocol tables for actual recommendations.
    timing=timing.split('Candidate one-PPR durations below')[0]
    phase=read('oct18_phase.md').replace('# T4:', '## T4:',1)
    phase+='\n\n![Phase echo trains](figures/physical_scanner_2026-10-18/phase_echo_trains.png)\n\n![Phase criteria and residuals](figures/physical_scanner_2026-10-18/phase_summary.png)\n\n![Phase magnitude comparisons](figures/physical_scanner_2026-10-18/phase_magnitude.png)\n\n![High-b phase diagnostics](figures/physical_scanner_2026-10-18/phase_highb.png)\n'
    chess=read('oct18_chess.md').replace('# T6/T10 CHESS and b0-reference analysis','## T6/T10: CHESS and b0-reference analysis',1)
    # Nested CHESS subsection levels are shifted for the integrated document.
    chess=chess.replace('\n### ', '\n#### ').replace('\n## T6 ', '\n### T6 ').replace('\n## T10 ', '\n### T10 ').replace('\n## Reproducibility', '\n### Reproducibility')
    chess+='\n\n![CHESS screen](figures/physical_scanner_2026-10-18/oct18_chess_screen.png)\n\n![CHESS ADC and b0 diagnostics](figures/physical_scanner_2026-10-18/oct18_chess_adc_b0.png)\n\n![T10 images](figures/physical_scanner_2026-10-18/oct18_chess_t10_images.png)\n'
    adc=read('oct18_adc.md')
    adc=re.sub(r'^#+ T9', '## T9', adc)
    adc=adc.replace('[Holz, Heil and Sacco, 2000](https://pubs.rsc.org/doi/b005319h).',
                    '[Holz, Heil and Sacco, 2000](https://pubs.rsc.org/doi/b005319h), also reproduced in the [NIST diffusion calibration service report, section 4.5.5](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.250-100.pdf).')
    adc+='\n\n![Directional ADC fits](figures/physical_scanner_2026-10-18/adc_directional.png)\n\n![Directional ADC image quality](figures/physical_scanner_2026-10-18/adc_images.png)\n'
    parts=[read('oct18_report_intro.md'),rf,phase,cs,chess,read('oct18_navigators.md'),
           timing,adc,'## T11/T12: stress limits\n'+stress,
           '## Test 13: same-RF opening/closing drift'+drift,
           read('oct18_report_recommendations.md')]
    report='\n\n'.join(s.strip() for s in parts)+'\n'
    # Validate every local Markdown artifact link/image at final document location.
    missing=[]
    for target in re.findall(r'\]\(([^)]+)\)',report):
        if target.startswith(('http:','https:','#')):continue
        if not (DOC.parent/target).exists():missing.append(target)
    if missing:raise ValueError('missing report targets: '+repr(missing))
    DOC.write_text(report,encoding='utf-8')
    print(f'{DOC}: {len(report)} characters; all local links exist')

if __name__=='__main__':main()
