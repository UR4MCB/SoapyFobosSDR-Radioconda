//==============================================================================
//  SDR plugin wrapper for RigExpert Fobos SDR API
//  LGPL-2.1 or above LICENSE
//  Package-ready cleanup: timeout-aware readStream and safer buffer handling
//==============================================================================

#include "SoapyFobosSDR.hpp"
#include <SoapySDR/Logger.hpp>
#include <SoapySDR/Formats.hpp>
#include <SoapySDR/Time.hpp>
#include <algorithm>
#include <chrono>
#include <cstring>
#include <limits>

std::vector<std::string> SoapyFobosSDR::getStreamFormats(const int direction, const size_t channel) const 
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %d)\n", __CLASS__, __FUNCTION__, direction, (int)channel);
#endif       
    if ((direction != SOAPY_SDR_RX) || (channel != 0))
    {
        throw std::runtime_error("RX channel 0 only");
    }
    return std::vector<std::string>{SOAPY_SDR_CF32};
}

std::string SoapyFobosSDR::getNativeStreamFormat(const int direction, const size_t channel, double &fullScale) const 
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %d)\n", __CLASS__, __FUNCTION__, direction, (int)channel);
#endif    
    if ((direction != SOAPY_SDR_RX) || (channel != 0))
    {
        throw std::runtime_error("RX channel 0 only");
    }
    fullScale = 1.0;
    return SOAPY_SDR_CF32;
}

SoapySDR::ArgInfoList SoapyFobosSDR::getStreamArgsInfo(const int direction, const size_t channel) const 
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %d)\n", __CLASS__, __FUNCTION__, direction, (int)channel);
#endif  
    SoapySDR::ArgInfoList result;
    if ((direction == SOAPY_SDR_RX) && (channel == 0))
    {
        SoapySDR::ArgInfo info;
        info.key = "buf_count";
        info.value = std::to_string(DEFAULT_BUFS_COUNT);
        info.name = "Buffers count in queue";
        info.description = "Number of Fobos async buffers queued inside the Soapy module";
        info.units = "buffers";
        info.type = SoapySDR::ArgInfo::INT;
        result.push_back(info);
    }
    return result;
}

/*******************************************************************
 * Async thread work
 ******************************************************************/
static void _rx_stock_callback(float* buf, uint32_t buf_length, void* ctx)
{
    SoapyFobosSDR * self = static_cast<SoapyFobosSDR *>(ctx);
    self->read_samples(buf, buf_length);
}

static void _rx_agile_callback(float *buf, uint32_t buf_length, struct fobos_sdr_dev_t* sender, void *user)
{
    (void)sender;
    SoapyFobosSDR * self = static_cast<SoapyFobosSDR *>(user);
    self->read_samples(buf, buf_length);
}

void SoapyFobosSDR::rx_async_thread_loop(void)
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s() started\n", __CLASS__, __FUNCTION__);
#endif      
    int result = -1;
    if (_dev_stock)
    {
        result = fobos_rx_read_async(_dev_stock, &_rx_stock_callback, this, static_cast<uint32_t>(_rx_buffs_count), static_cast<uint32_t>(_rx_buff_len));
    }
    else if (_dev_agile)
    {
        result = fobos_sdr_read_async(_dev_agile, &_rx_agile_callback, this, static_cast<uint32_t>(_rx_buffs_count), static_cast<uint32_t>(_rx_buff_len));
    }
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s() done: %d\n", __CLASS__, __FUNCTION__, result);
#endif
    (void)result;
    {
        std::lock_guard<std::mutex> lock(_rx_mutex);
        _running = false;
    }
    _rx_cond.notify_all();
}

void SoapyFobosSDR::read_samples(float* buf, uint32_t buf_length)
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(".");
    fflush(stdout);
#endif
    if (buf == nullptr)
    {
        return;
    }
    if (this->_rx_buff_len != buf_length)
    {
        SoapySDR_logf(SOAPY_SDR_ERROR, "Fobos callback buffer length mismatch: got %u expected %zu", buf_length, _rx_buff_len);
        if (_dev_stock)
        {
            fobos_rx_cancel_async(_dev_stock);
        }
        else if (_dev_agile)
        {
            fobos_sdr_cancel_async(_dev_agile);
        }
        return;
    }

    std::lock_guard<std::mutex> lock(_rx_mutex);
    if (!_running || _rx_bufs == nullptr)
    {
        return;
    }

    if (_rx_filled < _rx_buffs_count)
    {
        std::memcpy(_rx_bufs[_rx_idx_w], buf, _rx_buff_len * 2 * sizeof(float));
        _rx_idx_w = (_rx_idx_w + 1) % _rx_buffs_count;
        _rx_filled++;
    }
    else
    {
        _overruns_count++;
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
        printf("#");
        fflush(stdout);
#endif          
    }
    _rx_cond.notify_one();
}

/*******************************************************************
 * Stream API
 ******************************************************************/

SoapySDR::Stream *SoapyFobosSDR::setupStream(
        const int direction,
        const std::string &format,
        const std::vector<size_t> &channels,
        const SoapySDR::Kwargs &args)
{
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %s)\n", __CLASS__, __FUNCTION__, direction, format.c_str());
#endif      
    if (direction != SOAPY_SDR_RX)
    {
        throw std::runtime_error("!direction: only SOAPY_SDR_RX");
    }
    if (channels.size() > 1 || (channels.size() > 0 && channels.at(0) != 0))
    {
        throw std::runtime_error("!channels: only RX channel 0 is supported");
    }
    if (format != SOAPY_SDR_CF32)
    {
        throw std::runtime_error("!format: only SOAPY_SDR_CF32");
    }
    if (_rx_bufs != nullptr)
    {
        throw std::runtime_error("setupStream called while a stream is already configured");
    }

    _rx_buffs_count = DEFAULT_BUFS_COUNT;
    const auto it = args.find("buf_count");
    if (it != args.end())
    {
        const unsigned long requested = std::stoul(it->second);
        if (requested > 0 && requested <= static_cast<unsigned long>(std::numeric_limits<uint32_t>::max()))
        {
            _rx_buffs_count = static_cast<size_t>(requested);
        }
    }

    _rx_bufs = new float* [_rx_buffs_count];
    for (size_t i = 0; i < _rx_buffs_count; i++)
    {
        _rx_bufs[i] = new float [_rx_buff_len * 2];
    }
    return reinterpret_cast<SoapySDR::Stream *>(this);
}

void SoapyFobosSDR::closeStream(SoapySDR::Stream *stream)
{
    (void)stream;
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s()\n", __CLASS__, __FUNCTION__);
#endif 
    deactivateStream(stream);

    if (_rx_bufs)
    {
        for (size_t i = 0; i < _rx_buffs_count; i++)
        {
            delete[] _rx_bufs[i];
            _rx_bufs[i] = nullptr;
        }
        delete[] _rx_bufs;
    }
    _rx_bufs = nullptr;
}

size_t SoapyFobosSDR::getStreamMTU(SoapySDR::Stream *stream) const
{
    (void)stream;
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s()\n", __CLASS__, __FUNCTION__);
#endif     
    return _rx_buff_len;
}

int SoapyFobosSDR::activateStream(
        SoapySDR::Stream *stream,
        const int flags,
        const long long timeNs,
        const size_t numElems)
{
    (void)stream;
    (void)timeNs;
    (void)numElems;
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %lld, %d)\n", __CLASS__, __FUNCTION__, flags, timeNs, (int)numElems);
#endif     
    if (flags != 0)
    {
        return SOAPY_SDR_NOT_SUPPORTED;
    }
    if (_rx_bufs == nullptr)
    {
        return SOAPY_SDR_STREAM_ERROR;
    }
    if (_rx_async_thread.joinable())
    {
        return 0;
    }

    {
        std::lock_guard<std::mutex> lock(_rx_mutex);
        _rx_idx_w = 0;
        _rx_pos_r = 0;
        _rx_idx_r = 0;
        _rx_pos_w = 0;
        _rx_filled = 0;
        _running = true;
        _buff_counter = 0;
        _overruns_count = 0;
    }

    _rx_async_thread = std::thread(&SoapyFobosSDR::rx_async_thread_loop, this);
    return 0;
}

int SoapyFobosSDR::deactivateStream(SoapySDR::Stream *stream, const int flags, const long long timeNs)
{
    (void)stream;
    (void)timeNs;
#ifdef SOAPY_FOBOS_PRINT_DEBUG  
    printf(">>> %s::%s(%d, %lld)\n", __CLASS__, __FUNCTION__, flags, timeNs);
#endif     
    if (flags != 0)
    {
        return SOAPY_SDR_NOT_SUPPORTED;
    }

    {
        std::lock_guard<std::mutex> lock(_rx_mutex);
        _running = false;
    }
    _rx_cond.notify_all();

    if (_rx_async_thread.joinable())
    {
        if (_dev_stock)
        {
            fobos_rx_cancel_async(_dev_stock);
        }
        else if (_dev_agile)
        {
            fobos_sdr_cancel_async(_dev_agile);
        }
        _rx_async_thread.join();
    }
    return 0;
}

int SoapyFobosSDR::readStream(
        SoapySDR::Stream *stream,
        void * const *buffs,
        const size_t numElems,
        int &flags,
        long long &timeNs,
        const long timeoutUs)
{
    (void)stream;
    (void)timeNs;

    if (flags != 0)
    {
        return SOAPY_SDR_NOT_SUPPORTED;
    }
    if (buffs == nullptr || buffs[0] == nullptr)
    {
        return SOAPY_SDR_STREAM_ERROR;
    }

    std::unique_lock<std::mutex> lock(_rx_mutex);
    if (_rx_filled == 0 && _running)
    {
#ifdef SOAPY_FOBOS_PRINT_DEBUG        
        printf("w");
#endif
        if (timeoutUs < 0)
        {
            _rx_cond.wait(lock, [&] { return _rx_filled > 0 || !_running; });
        }
        else
        {
            const auto timeout = std::chrono::microseconds(timeoutUs);
            if (!_rx_cond.wait_for(lock, timeout, [&] { return _rx_filled > 0 || !_running; }))
            {
                return SOAPY_SDR_TIMEOUT;
            }
        }
    }

    if (_rx_filled == 0)
    {
        return _running ? SOAPY_SDR_TIMEOUT : 0;
    }

    const size_t samplesAvailable = _rx_buff_len - _rx_pos_r;
    const size_t samplesToCopy = std::min(samplesAvailable, numElems);
    float* src_buff = _rx_bufs[_rx_idx_r] + _rx_pos_r * 2;
    std::memcpy(buffs[0], src_buff, samplesToCopy * 2 * sizeof(float));

    _rx_pos_r += samplesToCopy;
    if (_rx_pos_r >= _rx_buff_len)
    {
        _rx_pos_r = 0;
        _rx_idx_r = (_rx_idx_r + 1) % _rx_buffs_count;
        _rx_filled--;
    }

    return static_cast<int>(samplesToCopy);
}
