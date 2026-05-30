//==============================================================================
//  SDR plugin wrapper for RigExpert Fobos SDR API
//  LGPL-2.1 or above LICENSE
//  Package-ready cleanup: separated Regular/Agile enumeration and backend filter
//==============================================================================

#include "SoapyFobosSDR.hpp"
#include <SoapySDR/Registry.hpp>
#include <SoapySDR/Logger.hpp>
#include <algorithm>
#include <cctype>
#include <sstream>
#include <string>
#include <vector>

namespace
{
struct FoundDevice
{
    std::string backend;
    std::string serial;
    int local_index;
    int global_index;
};

static std::string toLower(std::string value)
{
    std::transform(value.begin(), value.end(), value.begin(), [](unsigned char c) {
        return static_cast<char>(std::tolower(c));
    });
    return value;
}

static bool backendAllowed(const std::string &requested, const std::string &candidate)
{
    const std::string req = toLower(requested);
    if (req.empty() || req == "auto" || req == "all") return true;
    if ((req == "regular" || req == "stock" || req == "classic") && candidate == "regular") return true;
    if (req == "agile" && candidate == "agile") return true;
    return false;
}

static std::vector<std::string> splitSerials(const char *serials)
{
    std::vector<std::string> result;
    if (serials == nullptr) return result;

    std::istringstream ss(serials);
    std::string item;
    while (ss >> item)
    {
        result.push_back(item);
    }
    return result;
}

static std::vector<FoundDevice> enumerateDevices(const std::string &requestedBackend)
{
    std::vector<FoundDevice> devices;
    int global = 0;

    if (backendAllowed(requestedBackend, "regular"))
    {
        char stockSerials[1024] = {0};
        const int countStock = fobos_rx_list_devices(stockSerials);
        const std::vector<std::string> serials = splitSerials(stockSerials);
        for (int i = 0; i < countStock; ++i)
        {
            FoundDevice dev;
            dev.backend = "regular";
            dev.local_index = i;
            dev.global_index = global++;
            dev.serial = (i < static_cast<int>(serials.size())) ? serials[i] : std::string();
            devices.push_back(dev);
        }
    }

    if (backendAllowed(requestedBackend, "agile"))
    {
        char agileSerials[1024] = {0};
        const int countAgile = fobos_sdr_list_devices(agileSerials);
        const std::vector<std::string> serials = splitSerials(agileSerials);
        for (int i = 0; i < countAgile; ++i)
        {
            FoundDevice dev;
            dev.backend = "agile";
            dev.local_index = i;
            dev.global_index = global++;
            dev.serial = (i < static_cast<int>(serials.size())) ? serials[i] : std::string();
            devices.push_back(dev);
        }
    }

    return devices;
}
}

static std::vector<SoapySDR::Kwargs> findSDR(const SoapySDR::Kwargs &args)
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG
    printf(">>> findSDR()\n");
#endif
    std::vector<SoapySDR::Kwargs> results;

    const std::string requestedBackend = args.count("backend") ? args.at("backend") : "auto";
    const std::vector<FoundDevice> devices = enumerateDevices(requestedBackend);

    SoapySDR_logf(SOAPY_SDR_DEBUG, "Fobos: found %zu device(s)", devices.size());

    for (const auto &dev : devices)
    {
        if (args.count("serial") && args.at("serial") != dev.serial)
        {
            continue;
        }
        if (args.count("index") && std::stoi(args.at("index")) != dev.global_index)
        {
            continue;
        }

        SoapySDR::Kwargs devInfo;
        devInfo["driver"] = "fobos";
        devInfo["label"] = (dev.backend == "agile") ? "RigExpert Fobos SDR (Agile)" : "RigExpert Fobos SDR";
        devInfo["manufacturer"] = "RigExpert";
        devInfo["backend"] = dev.backend;
        devInfo["index"] = std::to_string(dev.global_index);
        devInfo["local_index"] = std::to_string(dev.local_index);
        if (!dev.serial.empty())
        {
            devInfo["serial"] = dev.serial;
        }

        results.push_back(devInfo);
    }

    return results;
}

static SoapySDR::Device *makeSDR(const SoapySDR::Kwargs &args)
{
    return new SoapyFobosSDR(args);
}

static SoapySDR::Registry registerFobosSDR("fobos", &findSDR, &makeSDR, SOAPY_SDR_ABI_VERSION);
