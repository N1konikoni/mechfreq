% A5 reference peaks from MATLAB envspectrum (Signal Processing Toolbox).
%
% Reads tests/data/a5_outer_race.csv (time,accel; written by tools/make_a5_signal.py),
% computes the Hilbert envelope spectrum with a 2-4 kHz band-pass, takes the largest bin
% within +-1 % of 1x and 2x BPFO, and writes tests/data/a5_matlab_peaks.csv (name,hz,fs,n).
% Method "hilbert" is passed explicitly because the documented default is "demod", and
% mechfreq.envelope_spectrum uses the Hilbert envelope. FilterOrder keeps its default.
%
%   matlab -batch "run('tools/a5_envspectrum.m')"

repo = fileparts(fileparts(mfilename('fullpath')));
inPath = fullfile(repo, 'tests', 'data', 'a5_outer_race.csv');
outPath = fullfile(repo, 'tests', 'data', 'a5_matlab_peaks.csv');

data = readtable(inPath);
t = data.time;
x = data.accel;
n = numel(x);
fs = (n - 1) / (t(end) - t(1));

nBalls = 9;
dBall = 0.3126;
dPitch = 1.537;
rpm = 1797;
bpfo = nBalls / 2 * (rpm / 60) * (1 - dBall / dPitch);

[es, f] = envspectrum(x, fs, 'Method', 'hilbert', 'Band', [2000 4000]);

fid = fopen(outPath, 'w');
assert(fid > 0, 'cannot open %s for writing', outPath);
fprintf(fid, 'name,hz,fs,n\n');
for k = 1:2
    target = k * bpfo;
    inWindow = find(abs(f - target) <= 0.01 * target);
    [~, j] = max(es(inWindow));
    fprintf(fid, '%dxBPFO,%.10f,%.10f,%d\n', k, f(inWindow(j)), fs, n);
end
fclose(fid);
fprintf('wrote %s (BPFO %.4f Hz, df %.6f Hz)\n', outPath, bpfo, f(2) - f(1));
