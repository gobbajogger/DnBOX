static uint32_t smk_free_arrows(uint32_t raw)
{
    for (uint32_t i=0; i<NB; ++i)
        if (panel.btn[i] == SMK_BTN_LEFT || panel.btn[i] == SMK_BTN_RIGHT)
            raw &= ~(1u << (panel.btn[i] - SMK_BTN_LEFT));
    return raw;
}
