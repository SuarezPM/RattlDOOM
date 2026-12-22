#define SLOPERANGE 2048

int SlopeDiv(unsigned int num, unsigned int den)
{
    unsigned ans;
    
    if (den < 512)
    {
        return SLOPERANGE;
    }
    else
    {
        ans = (num << 3) / (den >> 8);

        if (ans <= SLOPERANGE)
        {
            return ans;
        }
        else
        {
            return SLOPERANGE;
        }
    }
}
