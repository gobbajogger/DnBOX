static void ble_sx_answer(void)
{
    uint8_t m[35];
    uint32_t i, n;
    if (!ble_sx_reply || !nb_notifying)
        return;
    for (i = 0; i < sizeof m; i++) m[i] = 0;
    if (ble_sx_reply == 1u) {                     /* the same reply as usb.c apc40_device_inquiry */
        m[0] = 0xF0; m[1] = 0x7E; m[2] = ble_sx_ch; m[3] = 0x06; m[4] = 0x02;
        m[5] = 0x47; m[6] = 0x29; m[7] = 0x00; m[8] = 0x19;
        m[9] = 0x01; m[10] = 0x02; m[13] = 0x7F;
        m[34] = 0xF7;
        n = 35u;
    } else {                                      /* usb.c apc40_introduction_reply */
        m[0] = 0xF0; m[1] = 0x47; m[2] = 0x7F; m[3] = 0x29; m[4] = 0x61; m[5] = 0x00; m[6] = 0x09;
        m[16] = 0xF7;
        n = 17u;
    }
    if (nb_tx_start(m,n))
        ble_sx_reply = 0;                         /* sent (or refused): busy only waits */
}

