<CsoundSynthesizer>
<CsOptions>
; Render to a 16-bit WAV file instead of the sound card.
-W -o ../output/csound_melody.wav
</CsOptions>
<CsInstruments>
sr     = 44100
ksmps  = 32
nchnls = 1
0dbfs  = 1

giSine ftgen 1, 0, 16384, 10, 1
; Sawtooth by additive synthesis: 30 harmonics, amplitude 1/k.
giSaw  ftgen 2, 0, 16384, 10, 1.0000 0.5000 0.3333 0.2500 0.2000 0.1667 0.1429 0.1250 0.1111 0.1000 0.0909 0.0833 0.0769 0.0714 0.0667 0.0625 0.0588 0.0556 0.0526 0.0500 0.0476 0.0455 0.0435 0.0417 0.0400 0.0385 0.0370 0.0357 0.0345 0.0333

; One decaying partial: base frequency, ratio, amplitude, decay rate (1/s), note length.
opcode Partial, a, iiiii
  ifreq, iratio, iamp, idecay, idur xin
  aenv expon iamp, idur, iamp * exp(-idecay * idur)
  apart oscili aenv, ifreq * iratio, giSine
  xout apart
endop

; p4 = frequency (Hz), p5 = amplitude

; 1: additive sawtooth from a wavetable
instr 1
  aenv adsr 0.01, 0.1, 0.7, 0.1
  asig oscili p5 * aenv, p4, giSaw
  out asig
endin

; 2: additive bell, eight inharmonic partials that decay at different rates
instr 2
  iF = p4
  a1 Partial iF, 0.56, 1.0, 1.2, p3
  a2 Partial iF, 0.92, 0.6, 1.5, p3
  a3 Partial iF, 1.19, 0.9, 2.0, p3
  a4 Partial iF, 1.71, 0.5, 3.0, p3
  a5 Partial iF, 2.00, 0.8, 2.5, p3
  a6 Partial iF, 2.74, 0.4, 4.0, p3
  a7 Partial iF, 3.00, 0.3, 5.0, p3
  a8 Partial iF, 4.07, 0.2, 7.0, p3
  aenv linseg 0, 0.002, 1, p3 - 0.302, 1, 0.3, 0
  out p5 * aenv * (a1 + a2 + a3 + a4 + a5 + a6 + a7 + a8) / 4.7
endin

; 3: FM electric piano, ratio 1, index 2.5 decaying to 10 percent, tau 0.5 s
instr 3
  kt    line 0, p3, p3
  kndx  = 2.5 * (0.1 + 0.9 * exp(-kt / 0.5))
  aenv  adsr 0.003, 0.6, 0.4, 0.2
  asig  foscili p5 * aenv, p4, 1, 1, kndx, giSine
  out asig
endin

; 4: FM bell, ratio 3.5, index 6 decaying to 30 percent, tau 0.8 s
instr 4
  kt    line 0, p3, p3
  kndx  = 6 * (0.3 + 0.7 * exp(-kt / 0.8))
  aenv  adsr 0.001, 1.5, 0, 0.4
  asig  foscili p5 * aenv, p4, 1, 3.5, kndx, giSine
  out asig
endin
</CsInstruments>

<CsScore>
; Same melody as generate.py at 120 bpm (0.5 s per beat). Each note is its
; beat length plus 0.25 s so releases overlap. $I. is the instrument number.
#define MELODY(I) #
i $I. 0.0 0.75 261.63 0.8
i $I. 0.5 0.75 329.63 0.8
i $I. 1.0 0.75 392.00 0.8
i $I. 1.5 1.25 523.25 0.8
i $I. 3.0 0.75 493.88 0.8
i $I. 3.5 0.75 392.00 0.8
i $I. 4.0 0.75 329.63 0.8
i $I. 4.5 1.75 261.63 0.27
i $I. 4.5 1.75 329.63 0.27
i $I. 4.5 1.75 392.00 0.27
#

$MELODY(1)
s
$MELODY(2)
s
$MELODY(3)
s
$MELODY(4)
e
</CsScore>
</CsoundSynthesizer>
