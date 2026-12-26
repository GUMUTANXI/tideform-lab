"""Jointed guardians. The same paths and pivots drive the film and cut-outs.

Both puppets face right in local 1000 by 1000 artboards. Stage the second in
a reflected local coordinate system to preserve the dialogue axis.
"""
from dataclasses import dataclass
from math import sin, cos
from vector import (
    NAVY, NIGHT, JADE, MINT, CREAM, PEARL, GOLD, BRASS, COPPER, CINNABAR, LAGOON, BLUSH,
    NONE, EDGE, polar, tr, xy, around
)
from motifs import whirl, petal


@dataclass
class Pose:
    t: float = 0
    nod: float = 0             # degrees around the neck joint
    look: float = .35          # horizontal gaze, -1 to 1
    down: float = 0            # vertical gaze
    eyelid: float = 0          # 0 open, 1 shut
    mouth: float = 0           # lower beak or mouth opening
    mood: float = 0            # -1 worried, +1 smiling
    reach: float = 0           # far arm
    front: float = 0           # near arm
    sway: float = 0            # weighted rotation around hip
    ear: float = 0             # shell receiver
    jewel: bool = True
    swing: float = 0
    flare: float = 0           # eye or ear signal
    wind: float = 1


def eye(c,x,y,r,p,bird=False):
    """Inlaid iris follows a point. The two eyelids meet on an independent arc."""
    with c.g(tr(x,y,r/80)):
        if bird:
            c.c(0,0,98,'@lacquer',NAVY,4)
            c.c(0,0,93,'@gold',BRASS,1.7)
            c.c(0,0,84,'@glass',PEARL,2.3)
            c.a(0,0,89,202,300,PEARL,3,.94)
            c.a(0,0,89,17,144,BRASS,2,.95,'1 7')
            for a in (0, 90, 180, 270):
                c.c(*polar(0,0,91,a),4,'@glint',COPPER,1)
        h = max(0, 1-p.eyelid)
        # Geometry changes at both lids instead of scaling an eye texture.
        brow = -11*p.mood
        upper = 12-112*h+brow*(1-h)
        lower = 12+83*h+brow*(1-h)
        d = (f'M-74 9 C-67 {upper:.2f} 58 {upper-13*h:.2f} 72 1 '
             f'C66 {lower:.2f} -52 {lower+6*h:.2f} -74 9Z')
        if h>.035:
            c.p(d,'#fff5d9',NIGHT,7)
            ix,iy = 8+12*p.look,1+12*p.down
            with c.g(clip=c.clip(d)):
                c.c(ix,iy,61,NIGHT)
                c.c(ix,iy,57,'@sea' if bird else '@copper')
                c.c(ix,iy-5,46,'@lacquer',NIGHT,3)
                c.c(ix+2,iy-5,35,NIGHT)
                c.a(ix,iy,51,19,153,MINT if bird else GOLD,4,.85)
                c.a(ix,iy,43,56,128,GOLD,1.9,.9)
                for i in range(8):
                    a = 22+i*17
                    c.l('M'+xy(*polar(ix,iy,48,a))+'L'+xy(*polar(ix,iy,55,a)),CREAM,1.8,.62)
                c.e(ix-20,iy-23,16,15,PEARL)
                c.c(ix+10,iy-31,5.2,PEARL)
                c.c(ix+22,iy+10,5,PEARL,op=.76)
                c.star(ix+25,iy+20,11,CREAM)
                if p.flare>0:
                    c.c(ix+11,iy,62,'@aura',op=.94*p.flare)
                    c.star(ix+15,iy-2,12+13*p.flare,PEARL,p.flare)
        top = f'M-79 7 C-67 {upper:.2f} 58 {upper-13*h:.2f} 72 1'
        if h>.035:
            c.l(top,NIGHT,10)
            if bird:
                c.p('M-76 13 Q-72 -8 -64 -27 Q-83 -12 -96 -26 Q-96 -6 -76 13Z',NIGHT)
        else:
            curve = -38 - 25*p.mood
            c.l(f'M-70 11 Q1 {curve:.2f} 68 4',NIGHT,12)
            if bird:
                c.a(0,0,67,24,147,LAGOON,3)
        if bird and p.flare>0:
            c.c(0,0,98,NONE,CREAM,5,p.flare)
            c.star(-66,-66,33,PEARL,p.flare)


def sole(c, x, y, s, bird=True):
    with c.g(tr(x,y,s)):
        c.p('M-40 -95 L31 -95 Q25 -35 45 -23 Q70 -24 74 1 Q19 19 -52 9 Q-64 -8 -40 -46Z',
            '@lacquer',NIGHT,5)
        c.p('M-42 -54 Q0 -41 33 -55 L39 -29 Q4 -15 -50 -30Z','@coral' if bird else '@sea',GOLD,3)
        c.l('M-44 -45 Q-9 -34 31 -43',GOLD,2)
        c.p('M-52 -12 Q-20 4 10 -15 Q54 -40 76 -4 L77 4 Q34 21 -54 14Z','@gold' if bird else '@spray',NAVY,4)
        c.p('M18 -16 Q41 -29 48 -7 Q30 -14 18 -16Z',PEARL,op=.8)
        c.l('M-54 7 Q-19 14 73 2',BRASS if bird else EDGE,4)
        c.c(-22,-37,7,'@glint',COPPER,2)


def fan_tail(c,p):
    with c.g(around(416,663,7*sin(2.8*p.t)*p.wind)):
        c.p('M422 605 Q321 683 94 562 Q132 676 240 686 Q175 696 88 666 Q142 756 288 746 Q237 780 161 779 Q265 848 428 724Z','@lacquer',NIGHT,7)
        c.p('M405 637 Q266 737 108 579 Q164 666 281 687 Q346 691 405 637Z','@ivory',GOLD,2)
        c.p('M404 668 Q232 753 106 680 Q191 752 307 735 Q359 723 404 668Z','@spray',GOLD,2)
        c.p('M429 688 Q327 790 184 786 Q264 827 339 786Z','@ivory',GOLD,2)
        c.l('M121 608 Q263 731 395 650 M129 699 Q250 757 353 707 M207 791 Q274 812 372 757',GOLD,2.5)
        for x,y in [(172,674),(205,756),(135,568)]:
            c.c(x,y,4,GOLD)


def red_streamer(c,p):
    wave = 27*p.wind*sin(3*p.t+.2)
    wave2 = 31*p.wind*cos(3*p.t+.2)
    d = (f'M419 503 C226 612 235 {363+wave:.1f} 65 {434+wave2:.1f} '
         f'L124 {449+wave2:.1f} L82 {493+wave2:.1f} C204 {437+wave:.1f} 226 650 424 550Z')
    c.p(d,'@coral',NIGHT,5)
    c.l(f'M409 539 C250 650 210 {397+wave:.1f} 108 {475+wave2:.1f}',GOLD,4)
    c.l(f'M374 531 C250 605 215 {381+wave:.1f} 91 {437+wave2:.1f}',BLUSH,3,.9)
    c.p(f'M388 511 Q269 620 148 {518+wave:.1f} Q244 {639+wave:.1f} 367 579Z','@ember',GOLD,2.5)
    c.star(157,449+wave2*.68,11,PEARL)
    c.c(181,457+wave2*.54,4,GOLD)


def z_coat(c,p):
    with c.g(around(505,539,2*p.wind*sin(2.42*p.t))):
        c.p('M408 472 Q500 461 615 492 Q674 614 700 718 Q721 772 761 813 Q615 865 551 843 Q476 882 330 856 Q281 844 249 809 Q330 729 332 632Z','@lacquer',NIGHT,8)
        c.p('M532 547 Q629 593 663 742 L716 805 Q648 834 578 822Z','@sea',GOLD,3)
        c.p('M506 572 Q550 644 568 813 Q505 857 382 838 Q314 828 288 809 Q350 737 405 601Z','@coral',GOLD,4)
        c.p('M493 618 Q547 730 479 834 Q533 831 569 812 Q559 695 493 618Z','@ember')
        c.l('M306 793 Q390 845 550 805 M327 782 Q428 828 548 792 M593 810 Q649 821 705 797',GOLD,3.8)
        c.l('M363 813 Q457 848 531 817 M608 801 Q643 805 689 787',CREAM,2,1,'1.4 7')
        with c.g(tr(467,752,1.12,-12)):
            whirl(c,0,0,1.14)
            c.l('M-38 25 Q-3 10 10 20 Q30 28 53 5',GOLD,3)
            c.star(33,-23,9,CREAM)
        for i in range(3):
            c.p(f'M{608+20*i} {781-4*i} q-12 -10 -6 -35 q17 23 6 35Z','@glint')
    c.p('M414 482 L618 485 Q655 555 651 632 L390 651Z','@ember',NIGHT,5)
    c.p('M538 502 Q567 584 634 611 Q653 567 642 503Z','@ivory',BRASS,2)
    c.p('M556 521 Q536 570 541 631 L627 638 L591 571Z','@lacquer',GOLD,2)
    c.p('M359 638 Q469 671 651 627 L673 673 Q553 736 355 685Z','@lacquer',BRASS,5)
    c.l('M361 646 Q508 684 652 634 M360 681 Q524 725 667 668',GOLD,4)
    c.l('M390 663 Q499 690 613 662',GOLD,2,.95,'1 8')
    c.c(584,671,30,'@gold',NAVY,4)
    c.c(584,671,22,'@lacquer',PEARL,1.5)
    c.star(584,671,19,GOLD)
    c.c(584,671,6,'@coral')
    with c.g(around(584,693,p.swing*.5+5*sin(p.t*3))):
        c.l('M582 695 L588 749',GOLD,5)
        c.p('M588 721 Q591 739 608 764 Q588 778 566 765 Q582 743 588 721Z','@gold',COPPER,2)
        c.c(588,723,8,'@coral',GOLD,2)


def z_far(c,p):
    with c.g(around(590,550,-72*p.reach+3*sin(p.t*3))):
        c.p('M564 491 Q694 479 762 633 L710 687 Q645 670 574 601Z','@ember',NIGHT,7)
        c.p('M682 614 Q718 610 765 582 Q817 632 797 743 Q773 726 770 709 Q774 738 754 777 Q735 750 735 729 Q730 746 709 759 Q669 678 682 614Z','@porcelain',NIGHT,6)
        c.p('M751 603 Q765 660 794 702 Q803 662 751 603Z',PEARL)
        c.l('M738 731 Q720 667 696 643 M771 712 Q755 659 714 625',BRASS,3)
        c.p('M647 602 Q709 588 743 546 L771 591 Q740 637 662 647Z','@lacquer',GOLD,4)
        c.l('M656 611 Q717 603 747 561',GOLD,3)
        c.c(715,606,9,'@glint',COPPER,1)


def z_near(c,p):
    with c.g(around(400,563,-82*p.front+3*sin(p.t*2.7+.2))):
        c.p('M317 542 C275 586 261 697 227 777 Q264 779 298 747 Q277 795 282 820 Q350 794 371 751 Q358 791 367 810 Q451 759 471 640 Q481 520 393 502Z','@porcelain',NIGHT,7)
        c.p('M289 658 Q285 707 250 763 Q298 736 325 675Z','@ivory')
        c.p('M348 669 Q347 722 297 804 Q365 754 384 692Z',CREAM)
        c.l('M291 757 Q312 724 331 653 M369 760 Q386 715 390 665',BRASS,3.5)
        c.p('M255 765 Q279 745 304 696 Q282 742 245 763Z','@gold')
        c.p('M300 791 Q333 759 356 714 Q334 766 300 803Z','@gold')
        c.p('M381 782 Q411 740 418 692 Q419 738 381 796Z','@gold')
        c.p('M276 650 Q391 714 469 670 Q469 597 450 558 L293 573Z','@lacquer',GOLD,4)
        c.p('M285 632 Q372 704 463 649 L471 587 L301 559Z','@sea',GOLD,2)
        c.l('M278 643 Q379 706 464 661',CREAM,2,.87,'1 7')
        c.p('M282 591 Q280 545 328 497 Q425 436 484 552 Q493 614 455 644 Q418 636 394 608 Q373 631 324 631 Q289 613 282 591Z','@coral',NIGHT,6)
        c.p('M291 573 Q296 509 359 492 Q320 527 325 583 Q362 604 396 570 Q418 612 467 611 Q456 633 446 634 Q407 621 393 596 Q355 633 311 612Z','@ember')
        c.l('M291 583 Q317 644 390 591 Q422 635 453 634 M323 523 Q373 486 407 510',GOLD,4)
        c.c(372,547,30,'@gold',COPPER,2)
        c.c(372,547,23,'@coral',GOLD,2)
        c.p('M353 552 Q373 522 392 552 Q373 542 353 552Z',CREAM)
        c.c(373,555,6,CREAM)


def z_head(c,p):
    with c.g(around(509,473,p.nod)):
        # Three independently hinged crest feathers, behind the skull.
        with c.g(around(408,252,3.2*sin(p.t*3.1)*p.wind)):
            c.p('M457 228 C342 261 332 170 208 203 Q229 254 321 279 Q268 291 226 267 Q240 336 356 356Z','@porcelain',NIGHT,6)
            c.l('M223 213 Q256 249 367 266 M248 287 Q278 320 332 321',GOLD,3.5)
        with c.g(around(476,197,4*sin(p.t*2.6-.2)*p.wind)):
            c.p('M536 216 C438 220 311 205 244 66 Q335 115 408 115 Q523 110 603 187Z','@coral',NIGHT,6)
            c.p('M555 196 C410 224 327 163 262 82 Q351 163 439 142 Q509 141 555 196Z','@ember')
            c.l('M267 82 Q353 150 444 128 Q503 122 568 181',GOLD,4)
            c.l('M315 124 Q395 195 462 176',CREAM,2)
        c.p('M390 453 C296 405 297 271 382 208 C454 134 601 133 665 203 Q737 267 730 339 L752 382 Q746 430 661 463 Q604 509 502 501 Q440 501 390 453Z','@ivory',NIGHT,8)
        c.p('M355 281 Q373 184 490 164 Q627 137 689 242 Q615 184 556 253 Q495 193 355 281Z',PEARL)
        c.p('M371 428 Q332 409 300 422 Q326 389 323 356 Q277 391 223 354 Q278 342 312 290 Q355 209 449 212 Q504 215 551 257 Q598 210 670 233 Q729 256 735 330 L676 371 Q613 309 560 382 Q448 418 402 371 Q422 420 371 428Z','@lacquer',NIGHT,5)
        c.p('M253 357 Q364 279 388 279 Q442 263 508 274 Q457 208 378 236 Q338 249 307 311 Q288 342 253 357Z','@sea')
        c.p('M286 360 Q341 307 363 301 L431 296 Q379 302 372 337 Q344 366 286 360Z','@spray')
        c.l('M277 347 Q330 304 351 265 Q395 211 477 247 M314 400 Q368 387 398 350',GOLD,3.4)
        c.p('M338 391 Q285 456 234 421 Q271 492 398 467 Q466 538 615 484 Q507 470 470 405 Q437 366 338 391Z','@porcelain',NIGHT,5)
        c.p('M252 436 Q317 467 360 416 Q360 449 407 448 Q470 514 557 487 Q418 502 397 457 Q306 474 252 436Z',PEARL)
        c.p('M402 406 Q412 367 487 365 Q563 393 608 383 Q674 366 694 398 Q700 455 631 473 Q518 510 402 406Z',CREAM)
        c.p('M377 378 Q412 361 484 382 Q421 391 389 425 Q400 404 377 378Z','@coral')
        c.l('M389 390 Q423 379 452 382',GOLD,2)
        for x,y,r in [(439,408,7),(462,414,4),(424,420,3.7)]:
            c.c(x,y,r,CINNABAR)
        # Top knot and the sweep of the signal vane.
        with c.g(around(562,186,3.4*sin(p.t*2)*p.wind)):
            c.p('M601 209 Q530 172 491 103 Q544 140 616 85 Q592 134 617 159 Q673 163 705 136 Q695 196 641 227Z','@coral',NIGHT,5.5)
            c.p('M600 180 Q542 166 513 123 Q558 149 597 109 Q581 151 600 180Z','@ivory')
            c.p('M625 194 Q664 187 692 157 Q676 199 641 208Z','@gold')
        c.p('M330 230 Q386 263 419 218 Q473 152 562 178 Q612 196 628 234 Q563 200 511 241 Q459 282 411 277 Q365 273 330 230Z','@coral',NIGHT,5)
        c.l('M355 246 Q409 270 460 211 Q523 156 606 219',GOLD,4)
        c.p('M409 250 Q446 239 471 213 Q517 178 560 203 Q492 198 470 236 Q439 255 409 250Z','@ivory')
        c.c(640,234,25,'@gold',NAVY,3)
        c.c(640,234,17,'@sea',GOLD,1)
        c.star(640,234,13,PEARL)
        # Articulated bill, upper blade fixed.
        with c.g(around(653,385,2+16*p.mouth)):
            c.p('M631 383 Q671 435 738 424 Q787 420 830 388 Q783 378 711 350Z','@coral',NIGHT,6)
            c.p('M640 383 Q709 402 804 391 Q734 417 690 413Z',COPPER)
            c.l('M668 409 Q727 433 791 406',GOLD,2.5)
        c.p('M649 373 Q658 327 720 307 Q747 307 777 328 Q810 345 856 388 Q831 392 777 389 Q699 380 649 392Z','@gold',NIGHT,6)
        c.p('M705 334 Q758 333 837 380 Q758 374 697 379 Q729 352 705 334Z','@copper')
        c.l('M663 368 Q699 307 738 322 Q775 334 821 366',PEARL,3)
        c.e(738,346,8,4,COPPER)
        c.l('M650 392 Q656 396 667 395',NIGHT,4.2)
        c.p('M417 315 Q404 343 426 366 Q446 338 485 343 L477 300Z','@gold',NAVY,3)
        c.c(428,331,11,'@coral',GOLD,3)
        eye(c,553,321,78,p,True)
        with c.g(around(540,221,12*p.mood+2)):
            c.p('M438 240 Q503 185 567 203 Q618 218 625 252 Q580 223 533 229 Q482 231 438 240Z','@coral',NIGHT,4)
            c.l('M462 229 Q549 189 607 231',GOLD,3.4)
        c.c(336,350,22,'@gold',NAVY,3)
        c.c(336,350,13,'@coral',CREAM,2)
        c.star(336,350,10,PEARL)
        with c.g(around(336,350,6*sin(3.6*p.t)+p.swing*.33)):
            c.l('M334 368 L325 413',BRASS,6)
            c.l('M334 368 L325 413',GOLD,3)
            c.p('M326 388 Q359 419 319 447 Q291 421 326 388Z','@gold',COPPER,2)
            c.p('M325 397 Q343 419 319 438 Q302 421 325 397Z','@sea',GOLD,1.5)


def zhaowan(c,p):
    sole(c,432,910,1.05)
    sole(c,614,899,.95)
    with c.g(around(490,797,p.sway)):
        fan_tail(c,p)
        red_streamer(c,p)
        z_far(c,p)
        z_coat(c,p)
        z_near(c,p)
        c.p('M346 475 Q363 442 400 437 L666 443 Q722 483 661 531 Q628 534 591 550 Q539 593 470 559 Q390 559 346 475Z','@coral',NIGHT,6)
        c.p('M363 487 Q414 518 496 510 Q612 496 685 476 Q681 522 611 523 Q545 588 480 546 Q401 552 363 487Z','@ember')
        c.l('M354 472 Q393 522 470 519 Q608 529 675 488 M374 494 Q418 558 488 553 Q556 590 612 537',GOLD,4.5)
        c.p('M482 524 Q444 555 512 596 Q566 569 554 524Z','@gold',COPPER,3)
        c.p('M487 532 Q480 566 513 586 Q547 565 547 532Z','@sea',GOLD,2)
        c.star(516,549,19,PEARL)
        z_head(c,p)


def otter_tail(c,p):
    with c.g(around(402,734,6*sin(2.7*p.t))):
        c.p('M425 675 C217 834 95 728 157 580 C36 620 54 829 231 859 Q322 876 442 826Z','@lacquer',NIGHT,8)
        c.p('M148 595 C57 692 165 859 373 761 C186 912 59 782 96 672 Q103 630 148 595Z','@sea')
        c.l('M138 608 Q77 700 154 772 Q216 841 352 798',GOLD,3.7)
        c.l('M112 688 Q110 749 187 792',MINT,2.5)
        c.p('M97 754 Q140 764 161 735 L184 761 Q159 796 121 792Z','@gold',NAVY,3.5)
        c.l('M100 768 Q136 781 172 750',BRASS,3.2)
        c.c(196,805,4,GOLD)
        c.c(206,810,2.4,PEARL)


def otter_coat(c,p):
    with c.g(around(510,513,2*sin(p.t*2.75))):
        c.p('M362 474 Q307 572 312 660 Q314 789 239 824 Q246 861 376 868 Q406 883 455 874 Q550 861 568 840 Q732 865 778 810 Q681 766 684 608 Q682 519 626 484Z','@lacquer',NIGHT,8)
        c.p('M390 529 Q325 620 329 723 Q317 801 269 823 Q393 886 549 802 Q610 695 572 592Z','@sea',GOLD,3.8)
        c.p('M561 625 Q621 712 579 816 Q682 846 754 810 Q665 733 654 617Z','@glass',GOLD,4)
        c.p('M304 810 C366 841 449 796 467 752 Q448 823 492 819 Q423 866 283 821Z','@lacquer')
        c.p('M586 804 Q690 788 701 753 Q716 792 742 806 Q666 829 586 815Z','@lacquer')
        c.l('M286 824 Q418 875 549 800 M592 806 Q658 835 733 803',GOLD,3)
        c.l('M278 834 Q392 889 540 816 M598 826 Q701 849 753 810',JADE,2.6,1,'2 9')
        with c.g(tr(478,753,1,-19)):
            whirl(c,0,0,1.1)
            c.l('M-48 23 Q-31 9 0 14 Q18 17 43 -1',MINT,3.6)
            c.c(40,-26,4.4,GOLD)
            c.c(29,-43,2.8,CREAM)
        for i in range(3):
            c.l('M'+xy(606+i*4,767+i*15)+f' q{32+i*6} 4 61 -19',GOLD,2.8,.86)
    c.p('M423 452 Q492 447 639 479 L684 652 Q517 699 376 628Z','@sea',NIGHT,5)
    c.p('M484 488 Q527 579 605 617 Q659 575 652 475Z','@ivory',BRASS,3)
    c.p('M403 521 Q473 637 625 676 L667 651 Q551 568 510 494Z','@glass',GOLD,4)
    c.l('M479 537 Q549 620 652 662',MINT,3)
    c.p('M342 622 Q458 672 686 635 L697 694 Q502 741 323 686Z','@ember',NIGHT,6)
    c.p('M339 635 Q495 672 690 648 L690 676 Q481 714 332 673Z','@coral',GOLD,3)
    c.l('M344 651 Q446 684 672 661',CREAM,2.3,1,'1 8')
    with c.g(tr(599,675,.83)):
        c.c(0,0,48,'@gold',NIGHT,4)
        c.c(0,0,38,'@lacquer',GOLD,1.5)
        whirl(c,3,3,.78,-24,CREAM)
        c.star(20,-17,8,GOLD)
        with c.g(around(0,43,-6+9*sin(p.t*3.2))):
            c.l('M0 44 L0 98',GOLD,5)
            c.p('M0 74 Q-26 94 -23 139 Q-9 151 23 133 Q25 100 0 74Z','@coral',BRASS,3)
            c.l('M0 91 Q-1 110 -13 136 M4 89 Q14 116 8 138',GOLD,2)
            c.c(0,80,10,'@gold',NAVY,2)


def paw(c, x,y,s,angle):
    with c.g(tr(x,y,s,angle)):
        c.p('M-51 -55 Q-66 -19 -51 21 Q-47 43 -23 36 Q-9 61 16 45 Q45 38 42 8 Q61 -1 52 -27 Q40 -54 15 -67Z','@lacquer',NIGHT,5)
        c.p('M-13 -32 Q-58 -17 -30 14 Q-14 23 -6 19 Q22 31 30 4 Q34 -19 11 -26Z','@sea')
        c.e(-30,22,11,8,'@ivory')
        c.e(-4,34,11,8,'@ivory')
        c.e(21,25,10,8,'@ivory')
        c.e(38,-1,8,10,'@ivory')
        c.l('M-42 -33 Q-16 -20 19 -36',MINT,2)


def otter_far(c,p):
    with c.g(around(600,545,-69*p.reach+3*sin(2.42*p.t))):
        c.p('M583 502 Q614 477 659 503 Q704 525 724 575 L779 666 Q757 699 695 716 Q632 694 602 653Z','@lacquer',NIGHT,7)
        paw(c,760,704,1.1,-27+11*sin(3*p.t)*p.reach)
        c.p('M676 656 Q732 640 750 587 Q784 611 812 665 Q745 737 692 719Z','@sea',NIGHT,6)
        c.p('M684 688 Q728 695 786 626 L803 653 Q758 722 694 710Z','@gold',COPPER,2)
        c.l('M693 697 Q746 700 790 641',COPPER,2)
        c.p('M671 652 Q729 629 750 579 L767 604 Q744 653 686 670Z','@coral',GOLD,2.5)


def otter_near(c,p):
    with c.g(around(374,546,-93*p.front+3*sin(p.t*2.75+.6))):
        paw(c,322,742,1.18,22-16*p.front)
        c.p('M264 556 Q203 607 209 687 Q255 739 381 725 Q443 639 444 584 Q382 514 264 556Z','@lacquer',NIGHT,7)
        c.p('M225 630 Q267 666 394 651 Q386 690 372 707 Q272 721 223 678Z','@sea',GOLD,4)
        c.l('M227 660 Q292 696 384 679',GOLD,3)
        c.l('M225 669 Q292 705 379 689',MINT,2,.95,'1 7')
        c.p('M214 610 Q294 644 410 620 L405 646 Q291 678 208 636Z','@coral',GOLD,3)
        c.p('M232 579 Q231 502 327 486 Q422 465 460 560 Q453 614 405 643 Q353 647 325 615 Q291 638 232 579Z','@sea',NIGHT,6.5)
        c.p('M243 569 Q291 610 327 579 Q368 618 438 592 Q404 672 326 609 Q277 639 243 569Z','@lacquer')
        c.l('M239 573 Q284 627 329 596 Q373 638 432 608',GOLD,4.2)
        c.c(337,554,29,'@gold',NAVY,4)
        c.c(337,554,22,'@lacquer',CREAM,2)
        whirl(c,340,557,.45,0,MINT)


def shell_ear(c,p):
    with c.g(around(365,295,p.ear-3*sin(2.2*p.t))):
        c.p('M398 272 C394 197 341 116 236 147 C121 180 126 335 221 381 Q298 423 370 358 Q395 336 398 272Z','@lacquer',NIGHT,7)
        c.p('M362 224 Q312 103 196 186 Q134 262 202 335 Q186 274 241 217 Q286 179 362 224Z','@spray',GOLD,3)
        c.c(272,276,107,'@gold',NIGHT,5)
        c.c(272,276,99,'@sea',PEARL,2.7)
        c.c(272,276,88,'@lacquer',GOLD,2.5)
        c.a(272,276,94,219,400,CREAM,2,.9,'1 6')
        c.p('M348 251 C334 194 253 177 211 227 C159 304 271 380 314 314 C344 270 294 226 261 251 C237 270 256 305 278 291 C258 288 263 260 283 268 C325 287 275 338 242 302 C210 272 253 211 301 234 Q349 257 357 314 Q365 282 348 251Z','@coral',GOLD,3.6)
        c.l('M342 247 C310 189 230 204 217 253 M227 308 C258 348 309 318 302 292',CREAM,3)
        c.l('M244 324 Q278 348 310 321 M315 240 Q349 263 343 312',JADE,3.5)
        for i in range(3):
            c.c(*polar(272,276,80,116+i*12),4.8-i*.6,'@glint')
        c.c(276,280,11,'@gold',COPPER,2)
        c.star(276,278,8,PEARL)
        if p.flare>0:
            c.c(272,276,133,'@aura',op=p.flare*.8)
            c.star(274,275,17+19*p.flare,PEARL,p.flare)
            c.c(272,276,109,NONE,CREAM,2,p.flare)
        # Hinge remains on the shell after the removable petal leaves.
        c.c(246,381,21,'@gold',NAVY,4)
        c.c(246,381,12,'@coral',CREAM,2)
        with c.g(around(246,381,p.swing-8+6*sin(3.63*p.t))):
            c.l('M246 396 L246 422',BRASS,7)
            c.l('M246 396 L246 422',GOLD,3)
            c.e(246,422,9,12,NONE,GOLD,4)
            if p.jewel:
                petal(c,246,478,.98,lit=.16*p.flare)


def otter_head(c,p):
    with c.g(around(504,479,p.nod)):
        with c.g(around(659,272,1.5*sin(2.2*p.t)+p.ear*.23)):
            c.c(692,211,94,'@lacquer',NIGHT,6)
            c.c(692,211,78,'@sea',GOLD,3)
            c.c(692,211,59,'@coral',NAVY,4)
            c.c(692,211,44,'@ember',GOLD,2)
            c.l('M691 173 Q723 179 724 217 Q713 240 691 224 Q680 210 696 199',CREAM,3)
        c.p('M299 346 Q241 236 345 177 Q390 128 499 130 Q606 107 696 178 Q762 234 783 333 L798 364 L782 370 Q807 414 774 452 Q713 518 564 526 Q410 538 314 457 Q286 425 299 346Z','@lacquer',NIGHT,8)
        c.p('M302 296 Q271 199 432 151 Q513 121 625 147 Q732 193 766 303 Q692 212 631 292 Q541 201 448 272 Q377 219 302 296Z','@sea')
        c.p('M349 193 Q414 138 494 140 Q576 120 656 169 Q581 160 533 172 Q428 170 349 193Z',MINT,op=.5)
        c.p('M315 357 Q393 386 446 312 Q524 231 583 310 Q614 356 652 335 Q708 278 747 331 Q784 345 803 337 Q795 364 774 374 Q791 399 823 400 Q810 422 778 427 Q752 484 650 499 Q504 542 376 475 Q317 444 307 406 Q343 410 365 395 Q329 391 315 357Z','@porcelain',NIGHT,5.5)
        c.p('M347 374 Q408 377 436 340 Q481 297 514 309 Q452 366 480 400 Q406 437 373 454 Q347 433 330 415 Q391 410 416 383 Q375 396 347 374Z','@spray')
        c.p('M463 448 Q514 467 569 448 Q653 405 768 386 Q762 466 642 489 Q511 521 463 448Z',CREAM)
        # Decorative crest, three crossing tide tips and a copper clasp.
        with c.g(around(505,173,p.wind*4*sin(2.4*p.t))):
            c.p('M565 172 Q482 163 426 69 Q464 104 509 99 Q560 98 584 142 Q610 131 631 102 Q640 155 603 183Z','@sea',NIGHT,5)
            c.p('M448 90 Q516 119 554 156 Q485 138 448 90Z','@spray')
            c.p('M573 156 Q614 143 623 122 Q621 158 581 174Z','@gold')
            c.l('M458 100 Q506 121 542 134',GOLD,3)
        c.p('M360 202 Q460 131 577 178 Q614 183 669 169 Q719 188 738 236 Q678 198 638 233 Q614 273 590 245 Q527 171 360 202Z','@lacquer',GOLD,3)
        c.l('M418 183 Q527 158 611 213 Q680 175 713 208',JADE,4)
        c.l('M437 188 Q548 177 600 229',CREAM,2,.97,'1 7')
        c.c(609,207,29,'@gold',NAVY,3)
        c.c(609,207,21,'@coral',GOLD,2)
        c.p('M594 199 Q603 219 626 201 Q617 223 605 222 Q594 218 594 199Z',PEARL)
        c.c(611,199,4,GOLD)
        eye(c,520,320,62,p)
        eye(c,710,313,45,p)
        with c.g(around(516,247,15*p.mood-5)):
            c.p('M441 256 Q484 205 545 239 Q482 235 441 256Z','@ivory')
        with c.g(around(714,251,-16*p.mood+4)):
            c.p('M677 244 Q718 211 747 251 Q714 239 677 244Z','@ivory')
        for x,y,r in [(454,372,14),(477,375,9),(739,359,10)]:
            c.e(x,y,r,r*.7,'@coral',op=.92)
        # Rounded muzzle, whiskers, and the lower jaw.
        c.p('M517 383 Q524 346 584 343 Q625 331 655 347 C708 324 762 365 733 412 Q692 469 633 467 Q537 471 517 383Z','@ivory')
        if p.mouth>.04:
            m = 424+38*p.mouth
            c.p(f'M583 404 Q632 {386-12*p.mood:.1f} 690 398 Q680 {m:.1f} 634 {m:.1f} Q598 {m:.1f} 583 404Z',COPPER,NIGHT,4)
            if p.mouth>.28:
                c.p(f'M607 {m-13:.1f} Q630 {m-32:.1f} 660 {m-13:.1f} Q641 {m+7:.1f} 607 {m-13:.1f}Z',CINNABAR)
        c.p('M529 390 Q550 353 599 354 Q628 338 651 355 Q695 340 723 365 Q756 396 714 405 Q671 432 638 394 Q585 439 541 411Z',PEARL)
        c.l(f'M572 {399-12*p.mood:.1f} Q600 {434+4*p.mood:.1f} 637 393 Q668 {430+4*p.mood:.1f} 711 {395-12*p.mood:.1f}',NIGHT,5)
        c.l('M637 392 L638 374',NIGHT,5)
        c.p('M593 355 C595 330 668 330 675 350 C681 367 651 386 637 384 Q607 378 593 355Z','@lacquer',NIGHT,4)
        c.e(620,348,13,5,MINT)
        c.c(649,347,4.5,CREAM)
        for x,y in [(579,372),(556,386),(583,387),(688,368),(700,379)]:
            c.c(x,y,3.6,BRASS)
        c.l('M521 401 Q478 391 399 406 M538 411 Q466 416 420 441 M547 423 Q497 433 456 463',NAVY,3.8)
        c.l('M736 390 Q804 371 848 379 M734 404 Q809 397 851 417 M729 419 Q803 437 831 461',NAVY,3.8)
        c.l('M525 405 Q478 395 399 409 M743 392 Q802 378 847 382',GOLD,1.6)
        shell_ear(c,p)


def tinghui(c,p):
    sole(c,402,911,1.1,False)
    sole(c,608,898,1.06,False)
    with c.g(around(499,794,p.sway)):
        otter_tail(c,p)
        otter_far(c,p)
        otter_coat(c,p)
        otter_near(c,p)
        c.p('M323 481 Q388 444 513 450 L695 474 Q747 519 654 554 Q570 618 471 573 Q369 545 323 481Z','@coral',NIGHT,6)
        c.p('M358 504 Q496 531 545 536 Q607 507 699 502 Q683 559 588 567 Q530 605 358 504Z','@ember')
        c.l('M345 490 Q412 534 507 555 Q595 577 697 511 M428 548 Q553 616 656 546',GOLD,4)
        c.p('M487 535 Q502 575 553 582 Q520 643 448 609 Q481 580 487 535Z','@coral',GOLD,3)
        c.l('M468 611 Q510 604 531 579',CREAM,2.4)
        c.c(495,560,32,'@gold',NAVY,4)
        c.c(495,560,24,'@sea',GOLD,2)
        c.star(495,560,18,CREAM)
        otter_head(c,p)
