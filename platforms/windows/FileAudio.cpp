// Decode one local audio stream to interleaved Float32. Python handles downmix and resampling.
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <wrl/client.h>
#include <cstdio>
#include <fcntl.h>
#include <io.h>
#include <cwchar>

using Microsoft::WRL::ComPtr;

static void check(HRESULT hr) {
    if (FAILED(hr)) throw hr;
}

static void output(const void* data, size_t size) {
    if (fwrite(data, 1, size, stdout) != size) throw E_FAIL;
}

static void decode(const wchar_t* path) {
    ComPtr<IMFSourceReader> reader;
    check(MFCreateSourceReaderFromURL(path, nullptr, &reader));
    const DWORD audio = MF_SOURCE_READER_FIRST_AUDIO_STREAM;
    check(reader->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS, FALSE));
    check(reader->SetStreamSelection(audio, TRUE));
    ComPtr<IMFMediaType> type;
    check(MFCreateMediaType(&type));
    check(type->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio));
    check(type->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_Float));
    check(reader->SetCurrentMediaType(audio, nullptr, type.Get()));
    ComPtr<IMFMediaType> current;
    check(reader->GetCurrentMediaType(audio, &current));
    UINT32 rate, channels;
    check(current->GetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND, &rate));
    check(current->GetUINT32(MF_MT_AUDIO_NUM_CHANNELS, &channels));

    PROPVARIANT value = {};
    double duration = 0;
    if (SUCCEEDED(reader->GetPresentationAttribute(MF_SOURCE_READER_MEDIASOURCE,
                                                   MF_PD_DURATION, &value)) && value.vt == VT_UI8)
        duration = value.uhVal.QuadPart / 1e7;
    PropVariantClear(&value);
    output(&duration, sizeof duration);
    output(&rate, sizeof rate);
    output(&channels, sizeof channels);
    for (;;) {
        DWORD flags = 0;
        ComPtr<IMFSample> sample;
        check(reader->ReadSample(audio, 0, nullptr, &flags, nullptr, &sample));
        if (flags & (MF_SOURCE_READERF_ERROR | MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED))
            throw E_FAIL;
        if (sample) {
            ComPtr<IMFMediaBuffer> buffer;
            check(sample->ConvertToContiguousBuffer(&buffer));
            BYTE* data;
            DWORD size;
            check(buffer->Lock(&data, nullptr, &size));
            const auto written = fwrite(data, 1, size, stdout);
            check(buffer->Unlock());
            if (written != size) throw E_FAIL;
        }
        if (flags & MF_SOURCE_READERF_ENDOFSTREAM) break;
    }
}

int wmain(int argc, wchar_t** argv) {
    if (argc != 3 || wcscmp(argv[1], L"--file") || GetFileAttributesW(argv[2]) == INVALID_FILE_ATTRIBUTES)
        return 2;
    _setmode(_fileno(stdout), _O_BINARY);
    if (FAILED(CoInitializeEx(nullptr, COINIT_MULTITHREADED))) return 2;
    int result = 2;
    if (SUCCEEDED(MFStartup(MF_VERSION))) {
        try {
            decode(argv[2]);
            result = 0;
        } catch (HRESULT error) {
            fprintf(stderr, "Media Foundation HRESULT 0x%08lx\n", error);
        }
        MFShutdown();
    }
    CoUninitialize();
    return result;
}
