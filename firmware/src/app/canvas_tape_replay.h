/* SPDX-License-Identifier: GPL-3.0-only */
static void cv_tape_scene_begin(cv_tape_scene *scene)
{
    *scene=(cv_tape_scene){cv_tape_used,cv_tape_used,cv_tape_clear_color,ui_theme_light};
}
static void cv_tape_scene_end(cv_tape_scene *scene)
{
    scene->end=cv_tape_used;
}
static UI_DRAW void cv_tape_replay(const cv_tape_scene *scene, uint32_t y, uint32_t rows)
{
    cv_begin(240,rows,scene->bg);
    cv_row_base=y;
    cv_y0=y;
    cv_y1=y+rows;
    unsigned light=ui_theme_light;
    ui_theme_light=scene->light;
    for(unsigned i=scene->begin;i<scene->end;){
        cv_tape_record record;
        const uint8_t *p=(const uint8_t *)cv_tape_words+i;
        memcpy(&record,p,sizeof record);
        const uint8_t *data=p+sizeof record;
        i+=record.size;
        if(record.top>=y+rows || record.bottom<=y)continue;
        cv_oy=record.oy;
        const int16_t *a=(const int16_t *)data;
        switch(record.kind) {
        case CVT_RECT: {
            unsigned left=(uint16_t)a[0]&255u, right=(uint16_t)a[0]>>8;
            cv_rect(left,record.top-cv_oy,right-left,record.bottom-record.top,(uint16_t)a[1]);
            break;
        }
        case CVT_LINE: cv_line(a[0],a[1],a[2],a[3],(uint16_t)a[4]); break;
        case CVT_TRACE: cv_integer_trace(a[0],a+3,a[1],(uint16_t)a[2]); break;
        case CVT_TEXT:
            cv_text_clip(a[0],a[1],cv_tape_fonts[a[5]],(const char *)(data+12),(uint16_t)a[2],a[3],a[4]);
            break;
        case CVT_BOX: rounded_box(a[0],a[1],a[2],a[3],a[4],(uint16_t)a[5],a[6]); break;
        case CVT_DISC: {
            float f[3]; memcpy(f,data+2,sizeof f);
            disc(f[0],f[1],f[2],(uint16_t)a[0]); break;
        }
        case CVT_ARC: {
            /* All native arc calls use the radius-eight SMC geometry. Keeping
             * that radius out of the record preserves constant specialization. */
            float value; memcpy(&value,data+10,sizeof value);
            arc(a[0],a[1],8,value,(uint16_t)a[2],(uint16_t)a[3],a[4]); break;
        }
        case CVT_PLAY: play_icon(a[0],a[1],(uint16_t)a[2]); break;
        case CVT_ICON: ui_pictogram(a[0],a[1],a[2],a[3],(uint16_t)a[4]); break;
        case CVT_WAVE: draw_wave_glyph(a[0],a[1],a[2],a[3],(uint16_t)a[4],(uint16_t)a[5]); break;
        case CVT_PAT_GLYPH: pat_glyph_row(a[0],a[1],data+8,(uint16_t)a[2],a[3]); break;
        case CVT_POLY: {
            float points[2*(unsigned)a[0]];
            memcpy(points,data+4,sizeof points);
            cv_poly_aa(points,a[0],(uint16_t)a[1]); break;
        }
        case CVT_DRUM: {
            float f[2]; memcpy(f,data+10,sizeof f);
            dv_body_pictogram(a[0],a[1],a[2],a[3],f[0],f[1],(uint16_t)a[4]); break;
        }
#if X0X_GFINAL_CHANCE_PROBE && defined(X0X_HOST)
        case CVT_CHANCE: (void)chance_draw_prepared(a[0],a[1]); break;
#endif
        }
    }
    ui_theme_light=light;
}
#if CV_TAPE_THIN
_Static_assert(CV_TAPE_ROWS <= X0X_LCD_TILE_H, "raster slice exceeds a hash tile");
/* Pixels are a pure replay of these records and this rendering context.
 * Reject unchanged bands before decoding their fonts and drawing them again. */
static uint32_t cv_tape_commands_hash(const cv_tape_scene *scene, unsigned y, unsigned rows)
{
    uint32_t hash = 2166136261u ^ scene->bg ^ ((uint32_t)scene->light << 16) ^
                    ((uint32_t)gfx_xdata_ok << 24);
    hash = (hash ^ y ^ (rows << 8)) * 16777619u;
    for (unsigned i = scene->begin; i < scene->end;) {
        const uint16_t *words = cv_tape_words + i / sizeof *words;
        cv_tape_record record;
        memcpy(&record, words, sizeof record);
        i += record.size;
        if (record.top >= y + rows || record.bottom <= y) continue;
        for (unsigned n = 0; n < record.size / sizeof *words; ++n)
            hash = (hash ^ words[n]) * 16777619u;
    }
    return hash;
}

static void cv_tape_hash_slice(uint32_t next[X0X_LCD_TILE_COLS], unsigned rows)
{
    for (unsigned col = 0; col < X0X_LCD_TILE_COLS; ++col) {
        uint32_t hash = next[col];
        for (unsigned row = 0; row < rows; ++row) {
            const uint16_t *pixels = cv_px + row * X0X_LCD_WIDTH + col * X0X_LCD_TILE_W;
            for (unsigned x = 0; x < X0X_LCD_TILE_W; ++x)
                hash = (hash ^ pixels[x]) * 16777619u;
        }
        next[col] = hash;
    }
}

static void cv_tape_emit_slice(uint32_t dirty, unsigned panel_y, unsigned rows)
{
    cv_lcd_pos_t pos = {.y = panel_y
#if CV_TAPE_DMA_OVERLAY
                        , .tape_bytes = cv_tape_used
#endif
    };
    for (unsigned col = 0; col < X0X_LCD_TILE_COLS;) {
        if (!(dirty & (1u << col))) { ++col; continue; }
        const unsigned first = col++;
        while (col < X0X_LCD_TILE_COLS && col - first < X0X_LCD_MAX_COLS_PER_DMA &&
               (dirty & (1u << col)))
            ++col;
        cv_lcd_emit(&pos, cv_px, X0X_LCD_WIDTH, first * X0X_LCD_TILE_W, 0,
                    (col - first) * X0X_LCD_TILE_W, rows);
    }
}

/* Unchanged commands need no raster work. Changed bands retain the existing
 * 16x16 pixel hashes and bounded transfers, including when two different
 * command streams produce the same pixels. */
static UI_DRAW void cv_tape_tiles(const cv_tape_scene *scene, unsigned first, unsigned rows,
                                unsigned panel_y, uint32_t *hashes, int force, int hash_only)
{
    for (unsigned tile = 0; tile < rows; tile += X0X_LCD_TILE_H) {
        const unsigned height = rows - tile < X0X_LCD_TILE_H ? rows - tile : X0X_LCD_TILE_H;
        const uint32_t commands = cv_tape_commands_hash(scene, first + tile, height);
        if (!force && !hash_only && hashes[X0X_LCD_TILE_COLS] == commands) {
            hashes += LCD_TILE_HASH_COLS;
            continue;
        }
        hashes[X0X_LCD_TILE_COLS] = commands;
        uint32_t next[X0X_LCD_TILE_COLS];
        uint32_t dirty = 0;
        for (unsigned col = 0; col < X0X_LCD_TILE_COLS; ++col)
            next[col] = 2166136261u;
        for (unsigned row = 0; row < height; row += CV_TAPE_ROWS) {
            const unsigned h = height - row < CV_TAPE_ROWS ? height - row : CV_TAPE_ROWS;
            cv_tape_replay(scene, first + tile + row, h);
            cv_tape_hash_slice(next, h);
            if (force && !hash_only)
                cv_tape_emit_slice((1u << X0X_LCD_TILE_COLS) - 1u, panel_y + tile + row, h);
        }
        for (unsigned col = 0; col < X0X_LCD_TILE_COLS; ++col) {
            if (hashes[col] != next[col]) dirty |= 1u << col;
            hashes[col] = next[col];
        }
        hashes += LCD_TILE_HASH_COLS;
        if (dirty && !force && !hash_only)
            for (unsigned row = 0; row < height; row += CV_TAPE_ROWS) {
                const unsigned h = height - row < CV_TAPE_ROWS ? height - row : CV_TAPE_ROWS;
                cv_tape_replay(scene, first + tile + row, h);
                cv_tape_emit_slice(dirty, panel_y + tile + row, h);
            }
    }
}
#else
static UI_DRAW void cv_tape_tiles(const cv_tape_scene *scene, unsigned first, unsigned rows,
                          unsigned panel_y, uint32_t *hashes,int force,int hash_only)
{
    (void)hash_only;
    for(unsigned row=0;row<rows;row+=CV_TAPE_ROWS){
        unsigned h=rows-row<CV_TAPE_ROWS?rows-row:CV_TAPE_ROWS;
        cv_tape_replay(scene,first+row,h);
        cv_lcd_pos_t pos={.y = panel_y + row
#if CV_TAPE_DMA_OVERLAY
                            , .tape_bytes = cv_tape_used
#endif
        };
        x0x_lcd_tile_commit(cv_px,h,hashes+(row/CV_TAPE_ROWS)*X0X_LCD_TILE_COLS,force,cv_lcd_emit,&pos);
    }
}
#endif

static void cv_tape_main_band(const cv_tape_scene *scene,unsigned band)
{
    static uint8_t force;
    unsigned first=band*BAND_H;
    if(!band){
        force=!blit_hash[1] || !cv_tile_valid[1];
        /* A subsequent input invalidation must survive the remaining tiles. */
        blit_hash[1]=1;
        cv_tile_valid[1]=1;
    }
    cv_tape_tiles(scene,first,BAND_H,MAIN_Y+first,
                  main_tileh+band*LCD_TILE_ROWS(BAND_H)*LCD_TILE_HASH_COLS,force, 0);
}
static int cv_tape_finish_single(cv_tape_scene *scene)
{
    cv_tape_capturing=0;
    cv_tape_scene_begin(scene);
    scene->begin=0;
    return !cv_tape_error;
}
#if CV_TAPE_THIN
static void cv_tape_commit_header(void)
{
    cv_tape_scene scene;
    if (!cv_tape_finish_single(&scene)) return;
    int force = !blit_hash[0] || !cv_tile_valid[0];
    blit_hash[0] = 1;
    cv_tile_valid[0] = 1;
    cv_tape_tiles(&scene, 0, HDR_H, 0, header_tileh, force, 0);
}
#endif
static void cv_tape_commit_main(const cv_tape_scene tape[2])
{
    for(unsigned band=0;band<2;band++)cv_tape_main_band(&tape[band],band);
}
static void cv_tape_commit_main_band(unsigned band)
{
    cv_tape_scene scene;
    if(!cv_tape_finish_single(&scene))return;
    cv_tape_main_band(&scene,band);
}
static void cv_tape_commit_whole_main(void)
{
    cv_tape_scene scene;
    if(!cv_tape_finish_single(&scene))return;
    cv_tape_main_band(&scene,0);
    cv_tape_main_band(&scene,1);
}
static void cv_tape_commit_knob_scene(const cv_tape_scene *scene,int region)
{
    int force=!blit_hash[region] || !cv_tile_valid[region];
    blit_hash[region]=1;
    cv_tile_valid[region]=1;
    cv_tape_tiles(scene,0,KNOB_H,KNOB_Y,knob_tileh,force, 0);
}
static void cv_tape_commit_knobs(int region)
{
    cv_tape_scene scene;
    if(!cv_tape_finish_single(&scene))return;
    cv_tape_commit_knob_scene(&scene,region);
}
static uint32_t cv_tape_full_hash(const cv_tape_scene *scene,unsigned rows)
{
    uint32_t hash=2166136261u;
    for(unsigned row=0;row<rows;row+=CV_TAPE_ROWS){
        unsigned h=rows-row<CV_TAPE_ROWS?rows-row:CV_TAPE_ROWS;
        cv_tape_replay(scene,row,h);
        for(unsigned i=0;i<cv_w*cv_h;i++)hash=(hash^cv_px[i])*16777619u;
    }
    return hash^(240u<<16)^rows;
}
static void cv_tape_lcd_full(const cv_tape_scene *scene,unsigned rows,unsigned x,unsigned y)
{
    enum { CHUNK=(CV_TAPE_ROWS/3u)*3u };
    for(unsigned row=0;row<rows;row+=CHUNK){
        unsigned h=rows-row<CHUNK?rows-row:CHUNK;
        cv_tape_replay(scene,row,h);
        cv_lcd_full(x,y+row);
    }
}
static void cv_tape_commit_full(int region,uint32_t x,uint32_t y)
{
    cv_tape_scene scene;
    unsigned rows=cv_h;
    if(!cv_tape_finish_single(&scene))return;
    uint32_t h=cv_tape_full_hash(&scene,rows);
    if(h!=blit_hash[region]){
        blit_hash[region]=h;
        cv_tile_valid[region]=0;
        cv_tape_lcd_full(&scene,rows,x,y);
    }
}
static void cv_tape_commit_popup(void)
{
    cv_tape_scene scene;
    if(!cv_tape_finish_single(&scene))return;
    if(!blit_hash[3] || !cv_tile_valid[3]){
#if CV_TAPE_THIN
        cv_tape_tiles(&scene, 0, KNOB_H, KNOB_Y, knob_tileh, 0, 1);
#else
        for(unsigned row=0;row<KNOB_H;row+=CV_TAPE_ROWS){
            unsigned h=KNOB_H-row<CV_TAPE_ROWS?KNOB_H-row:CV_TAPE_ROWS;
            cv_tape_replay(&scene,row,h);
            for(unsigned col=0;col<X0X_LCD_TILE_COLS;col++)
                knob_tileh[(row/CV_TAPE_ROWS)*X0X_LCD_TILE_COLS+col]=
                    x0x_lcd_tile_hash(cv_px,240,col*X0X_LCD_TILE_W,0,h);
        }
#endif
        blit_hash[3]=1;
        cv_tile_valid[3]=1;
        popup_knob_full_hash=0;
        cv_tape_lcd_full(&scene,KNOB_H,0,KNOB_Y);
        return;
    }
#if CV_TAPE_THIN
    /* The command keys already reject unchanged rows before raster work. */
    cv_tape_commit_knob_scene(&scene,3);
#else
    uint32_t hash=cv_tape_full_hash(&scene,KNOB_H);
    if(hash!=popup_knob_full_hash){
        cv_tape_commit_knob_scene(&scene,3);
        popup_knob_full_hash=hash;
    }
#endif
}
