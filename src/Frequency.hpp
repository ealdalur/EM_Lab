#pragma once
// Frequencies for display: the unit (Hz, kHz, MHz, GHz, THz) follows the value, so a
// 300 MHz scene reads "300 MHz" rather than "0.3 GHz".

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

struct FrequencyUnit {
    double scale;     // value in this unit = frequency in Hz * scale
    const char* name;
};

// The largest unit in which the value is at least 1 (Hz below 1 kHz).
inline FrequencyUnit frequencyUnit(double hz) {
    const double a = std::abs(hz);
    if (a >= 1e12) return {1e-12, "THz"};
    if (a >= 1e9) return {1e-9, "GHz"};
    if (a >= 1e6) return {1e-6, "MHz"};
    if (a >= 1e3) return {1e-3, "kHz"};
    return {1.0, "Hz"};
}

// "300 MHz", "1.575 GHz", "13.56 MHz": `digits` significant digits.
inline std::string formatFrequency(double hz, int digits = 4) {
    const FrequencyUnit u = frequencyUnit(hz);
    char buf[48];
    std::snprintf(buf, sizeof(buf), "%.*g %s", digits, hz * u.scale, u.name);
    return buf;
}

// "382.6 - 401.5 MHz": both ends in the unit of the upper one, with the same decimals
// (`digits` significant digits on the upper end).
inline std::string formatFrequencyRange(double loHz, double hiHz, int digits = 4) {
    const double top = std::max(std::abs(loHz), std::abs(hiHz));
    const FrequencyUnit u = frequencyUnit(top);
    const int magnitude = top > 0.0 ? static_cast<int>(std::floor(std::log10(top * u.scale))) : 0;
    const int decimals = std::max(0, digits - 1 - magnitude);
    char buf[80];
    std::snprintf(buf, sizeof(buf), "%.*f - %.*f %s", decimals, loHz * u.scale, decimals, hiHz * u.scale, u.name);
    return buf;
}
