/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef X0X_UI_THEME_H
#define X0X_UI_THEME_H
/* Complete materials follow the existing revision-13 palette byte. */
static uint8_t ui_theme_light;
static const uint16_t ui_material[2][16] = {
    {
        /* The dark face also backs the preblended BREAK chance glyph. */
        RGB(8,12,16), RGB(16,26,31), RGB(56,64,69), RGB(42,48,53), RGB(28,34,38), RGB(5,8,11),
        RGB(34,45,49), RGB(139,150,155), RGB(49,59,64),
        RGB(236,240,240), RGB(233,238,238), RGB(174,183,184), RGB(153,163,165), RGB(56,64,69),
        RGB(143,191,121), RGB(196,155,69)
    },
    {
        RGB(240,237,230), RGB(250,248,241), RGB(188,188,179), RGB(214,211,203), RGB(171,172,164), RGB(153,155,146),
        RGB(226,226,217), RGB(91,101,96), RGB(145,153,148),
        RGB(30,36,35), RGB(30,36,35), RGB(63,72,69), RGB(76,84,81), RGB(188,188,179),
        RGB(36,91,43), RGB(130,84,14)
    }
};
#define UI_N_BASE ui_material[ui_theme_light][0]
#define UI_N_FACE ui_material[ui_theme_light][1]
#define UI_N_EDGE ui_material[ui_theme_light][2]
#define UI_N_LEFT ui_material[ui_theme_light][3]
#define UI_N_SIDE ui_material[ui_theme_light][4]
#define UI_N_SHADOW ui_material[ui_theme_light][5]
#define UI_N_SELECT ui_material[ui_theme_light][6]
#define UI_N_SELECT_EDGE ui_material[ui_theme_light][7]
#define UI_N_SELECT_SIDE ui_material[ui_theme_light][8]
#define UI_N_INK ui_material[ui_theme_light][9]
#define UI_N_WHITE ui_material[ui_theme_light][10]
#define UI_N_GRAY ui_material[ui_theme_light][11]
#define UI_N_DIM ui_material[ui_theme_light][12]
#define UI_N_LINE ui_material[ui_theme_light][13]
#define UI_N_ACCENT ui_material[ui_theme_light][14]
#define UI_N_AMBER ui_material[ui_theme_light][15]
#endif
