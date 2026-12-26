// The switch of EV_DoLockedDoor (p_doors.c of Chocolate Doom 3.1.1, GPL-2.0-or-later), with what it doesn't need taken out.
#include <stdio.h>

typedef enum { it_bluecard, it_yellowcard, it_redcard, it_blueskull, it_yellowskull, it_redskull, NUMCARDS } card_t;
typedef struct { int cards[NUMCARDS]; } player_t;
typedef struct { short special; } line_t;

static int EV_DoDoor(line_t *line) { (void)line; return 1; }

static int EV_DoLockedDoor(line_t *line, player_t *p)
{
    switch (line->special)
    {
      case 99:  // Blue Lock
      case 133:
        if (!p->cards[it_bluecard] && !p->cards[it_blueskull])
            return 0;
        break;

      case 134: // Red Lock
      case 135:
        if (!p->cards[it_redcard] && !p->cards[it_redskull])
            return 0;
        break;

      case 136: // Yellow Lock
      case 137:
        if (!p->cards[it_yellowcard] && !p->cards[it_yellowskull])
            return 0;
        break;
    }

    return EV_DoDoor(line);
}

int main(void)
{
    for (int special = 0; special < 256; special++)
    {
        for (int keys = 0; keys < 64; keys++)
        {
            player_t p;
            line_t line = { (short)special };
            for (int card = 0; card < NUMCARDS; card++)
                p.cards[card] = keys >> card & 1;
            putchar(EV_DoLockedDoor(&line, &p) ? '1' : '0');
        }
        putchar('\n');
    }
}
