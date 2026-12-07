cmem

% [fname, pname] = uigetfile('C:\PJD\Customers\*.mrd','Open');
[fname, pname] = uigetfile('X:\Engineering\System Hardware\Electronics Rack\EVO\Anthony''s EVO Info\MRD\*.mrd','Open');
    path_and_name = [pname, fname];
    fopen(path_and_name);
    
    data = mread3d(path_and_name);
    fclose('all');
    clear pname fname
    
dat = permute(data.data, [1,6,2,3,4,5]);

sample_period_string_start = strfind(data.parameters, 'sample_period, ');
sample_period_location = strfind(data.parameters(sample_period_string_start:sample_period_string_start + 100), ' ');
sample_period_string = data.parameters(sample_period_string_start + sample_period_location(1):sample_period_string_start+sample_period_location(2) - 3);
sample_period_us = str2num(sample_period_string)/10;
clear sample_period_string_start sample_period_location sample_period_string

timescale_us = linspace(sample_period_us, data.samples.*sample_period_us, data.samples);
timescale_ms = timescale_us./1000;
timescale_s = timescale_ms./1000;
timescale_hr = timescale_s./3600;

freqrange = 1/timescale_s(1);

freqscale_Hz = linspace(-(freqrange/2), freqrange/2-freqrange/data.nex, data.nex);
freqscale_kHz = freqscale_Hz./1000;

Rx_gain_start_string_start = strfind(data.parameters, 'rxgain_start,');
Rx_gain_start_string_segments = strsplit(data.parameters(Rx_gain_start_string_start + 14:Rx_gain_start_string_start + 35));
Rx_gain_start_ddB = str2double(Rx_gain_start_string_segments(1));
Rx_gain_start_dB = Rx_gain_start_ddB/10;
clear Rx_gain_start_string_start Rx_gain_start_string_segments

Rx_gain_end_string_start = strfind(data.parameters, 'rxgain_end,');
Rx_gain_end_string_segments = strsplit(data.parameters(Rx_gain_end_string_start + 12:Rx_gain_end_string_start + 35));
Rx_gain_end_ddB = str2double(Rx_gain_end_string_segments(1));
Rx_gain_end_dB = Rx_gain_end_ddB/10;
clear Rx_gain_end_string_start Rx_gain_end_string_segments

gainscale_dB = linspace(Rx_gain_start_dB, Rx_gain_end_dB, (Rx_gain_end_ddB - Rx_gain_start_ddB + 1));


figure(2)
mesh(gainscale_dB, timescale_ms, real(dat))
xlabel('total gain, dB')
ylabel('acquisition time, ms')
zlabel('amplitude')
% axis([min(gainscale_dB) max(gainscale_dB) min(timescale_ms) max(timescale_ms) 0 1.1*max(max(abs(dat)))])

% subplot(222)
% figure()
% plot(gainscale_dB, std(dat))
% xlabel('total gain, dB')
% ylabel('standard deviation')
% axis([min(gainscale_dB) max(gainscale_dB) 0 1.1*max(std(dat))])

figure()
% subplot(122)
semilogy(gainscale_dB, mean(abs(dat(round(data.samples/5):data.samples, 1:end) )), '.')
xlabel('total gain, dB')
ylabel('mean magnitude')
axis([min(gainscale_dB) max(gainscale_dB) 0 1.1*max(mean(abs(dat)))])
grid on
title({path_and_name, [num2str(1000/sample_period_us), ' kHz acquisition bandwidth, ', num2str(data.samples), ' samples per acquisition'], [' ']})