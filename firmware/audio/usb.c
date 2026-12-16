#include "tusb.h"
#include "audio.h"

// Laboratory identifiers only. Assign a real VID and PID before distribution.
static const tusb_desc_device_t device = {.bLength = sizeof(tusb_desc_device_t),
                                          .bDescriptorType = TUSB_DESC_DEVICE,
                                          .bcdUSB = 0x0200,
                                          .bDeviceClass = TUSB_CLASS_MISC,
                                          .bDeviceSubClass = MISC_SUBCLASS_COMMON,
                                          .bDeviceProtocol = MISC_PROTOCOL_IAD,
                                          .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
                                          .idVendor = 0xcafe,
                                          .idProduct = 0x235b,
                                          .bcdDevice = 0x0001,
                                          .iManufacturer = 1,
                                          .iProduct = 2,
                                          .bNumConfigurations = 1};

enum {
    CLOCK_ID = 4,
    MIC_ID = 1,
    STREAM_ID = 3,
    TOTAL = TUD_CONFIG_DESC_LEN + CFG_TUD_AUDIO_FUNC_1_DESC_LEN
};

// UAC2 Type I mono PCM with one fixed clock and no software volume or mute unit.
static const uint8_t config[] = {
    TUD_CONFIG_DESCRIPTOR(1, 2, 0, TOTAL, 0, 250),
    TUD_AUDIO_DESC_IAD(0, 2, 0),
    TUD_AUDIO_DESC_STD_AC(0, 0, 2),
    TUD_AUDIO_DESC_CS_AC(0x0200, AUDIO_FUNC_MICROPHONE,
                         TUD_AUDIO_DESC_CLK_SRC_LEN + TUD_AUDIO_DESC_INPUT_TERM_LEN +
                             TUD_AUDIO_DESC_OUTPUT_TERM_LEN,
                         0),
    TUD_AUDIO_DESC_CLK_SRC(CLOCK_ID, AUDIO_CLOCK_SOURCE_ATT_INT_FIX_CLK,
                           AUDIO_CTRL_R << AUDIO_CLOCK_SOURCE_CTRL_CLK_FRQ_POS, 0, 0),
    TUD_AUDIO_DESC_INPUT_TERM(MIC_ID, AUDIO_TERM_TYPE_IN_GENERIC_MIC, 0, CLOCK_ID, 1, 0, 0, 0, 0),
    TUD_AUDIO_DESC_OUTPUT_TERM(STREAM_ID, AUDIO_TERM_TYPE_USB_STREAMING, 0, MIC_ID, CLOCK_ID, 0, 0),
    TUD_AUDIO_DESC_STD_AS_INT(1, 0, 0, 0),
    TUD_AUDIO_DESC_STD_AS_INT(1, 1, 1, 0),
    TUD_AUDIO_DESC_CS_AS_INT(STREAM_ID, 0, AUDIO_FORMAT_TYPE_I, AUDIO_DATA_FORMAT_TYPE_I_PCM, 1, 0,
                             0),
    TUD_AUDIO_DESC_TYPE_I_FORMAT(2, 16),
    TUD_AUDIO_DESC_STD_AS_ISO_EP(0x81, TUSB_XFER_ISOCHRONOUS | TUSB_ISO_EP_ATT_ASYNCHRONOUS,
                                 2 * MAX_PACKET, 1),
    TUD_AUDIO_DESC_CS_AS_ISO_EP(0, 0, 0, 0)};
_Static_assert(sizeof config == TOTAL, "USB descriptor length");

const uint8_t *tud_descriptor_device_cb(void) {
    return (const uint8_t *)&device;
}
const uint8_t *tud_descriptor_configuration_cb(uint8_t index) {
    return index == 0 ? config : NULL;
}

const uint16_t *tud_descriptor_string_cb(uint8_t index, uint16_t language) {
    (void)language;
    static uint16_t text[32];
    static const char *names[] = {NULL, "INDEX lab", "INDEX PTT mic - DEV ONLY"};
    unsigned n = 0;
    if (!index)
        text[++n] = 0x0409;
    else if (index < TU_ARRAY_SIZE(names)) {
        const char *p = names[index];
        while (*p && n < 31)
            text[++n] = (uint8_t)*p++;
    } else
        return NULL;
    text[0] = (TUSB_DESC_STRING << 8) | (2 + 2 * n);
    return text;
}

bool tud_audio_get_req_entity_cb(uint8_t port, const tusb_control_request_t *r) {
    // All USB scalar fields and the RP2350 are little-endian.
    static uint32_t rate = PCM_MS * 1000u;
    static audio_control_range_4_n_t(1)
        range = {.wNumSubRanges = 1, .subrange = {{.bMin = 16000, .bMax = 16000, .bRes = 0}}};
    if ((r->wIndex >> 8) != CLOCK_ID || r->wValue != (AUDIO_CS_CTRL_SAM_FREQ << 8))
        return false;
    if (r->bRequest == AUDIO_CS_REQ_CUR)
        return tud_control_xfer(port, r, &rate, sizeof rate);
    if (r->bRequest == AUDIO_CS_REQ_RANGE)
        return tud_control_xfer(port, r, &range, sizeof range);
    return false;
}
