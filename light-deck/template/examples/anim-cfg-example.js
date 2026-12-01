/* Example CFG from a worked deck (paste into js/anim.js, keyed by your slide ids) */
    var CFG = {
      sC1ex:  { pulse: ['.newring'] },
      sC2ex:  { gx: ['.r-bar-o', '.r-bar-b'] },
      sC4:    { pulse: ['.bx-ring-o'] },
      sC4ex:  { pulse: ['.bx-ring-b'] },
      sC5:    { march: ['.lp.back'] },
      sC5ex:  { gx: ['.bar-w', '.bar-t'], count: [['.num-w', 10, '{n}'], ['.num-t', 15, '{n}']] },
      sC6:    { gx: ['.seg-h', '.seg-p', '.seg-o'] },
      sC7:    { gy: ['.bar-n, .bar-d'] },
      sC8:    { pulse: ['.pickring'] },
      sC8ex:  { gx: ['.tb-bar i'] },
      sRouter: { count: [['.rt-cs', 70, '~{n}% of traffic', 0], ['.rt-cs', 22, '~{n}%', 1], ['.rt-cs', 8, '~{n}%', 2]] }
    };
