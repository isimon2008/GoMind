"""Chinese translations of the text the server sends.

Keys are the English text, so English needs no table: `tr(text, "en")` returns
the text unchanged. Text with numbers uses templates, filled in with `tr(template, lang, **values)`.
"""

from gomind.joseki import chinese_texts as joseki_chinese_texts
from gomind.lessons import GAME, KOMI, WHITE_MARGIN

LANGUAGES = ("en", "zh")

ZH = {
    "AlphaGo's move 37": "AlphaGo 第 37 手",
    "Game 2 against Lee Sedol, 2016. A shoulder hit on the fifth line that commentators first thought was a mistake.":
        "2016 年对李世石第二局。五路肩冲，解说的职业棋手起初都以为是错着。",
    "Lee Sedol's move 78": "李世石第 78 手",
    "Game 4 against AlphaGo, 2016. Called the \"divine move\", it won Lee Sedol's only game of the match.":
        "2016 年对 AlphaGo 第四局。被称为“神之一手”，为李世石赢下了这次比赛中唯一的一盘。",
    "Black wins by resignation.": "黑方中盘胜（对手认输）。",
    "White wins by resignation.": "白方中盘胜（对手认输）。",
    "Black wins on time.": "黑方超时胜。",
    "White wins on time.": "白方超时胜。",
    "Black wins by {points} points.": "黑方胜 {points} 目。",
    "White wins by {points} points.": "白方胜 {points} 目。",
    "No game has that invite code. Check the code and try again.": "没有这个邀请码的对局。请检查邀请码后再试。",
    "Someone else has already joined that game.": "已经有别人加入了这盘棋。",
    "Your opponent has not joined yet.": "对手还没有加入。",
    "This game is over.": "这盘棋已经结束了。",
    "It is your opponent's turn.": "现在轮到对手下。",
    "That game has already started.": "这盘棋已经开始了。",
    "Black leads by about {points} points.": "黑方大约领先 {points} 目。",
    "{summary} Black's chance of winning: about {chance}%. (Komi of 7.5 is counted.)": "{summary}黑方胜率：约 {chance}%。（已计入 7.5 目贴目。）",
    "Boards can be 9×9, 13×13, or 19×19.": "棋盘可以是 9×9、13×13 或 19×19。",
    "Board size": "棋盘大小",
    # ---------- The 15 rules ----------
    "Board": "棋盘",
    "A standard Go board has 19 horizontal lines and 19 vertical lines, creating 361 intersections. Stones are placed on intersections, not inside squares.":
        "标准围棋棋盘有 19 条横线和 19 条竖线，共 361 个交叉点。棋子下在交叉点上，而不是格子里。",
    "Stones": "棋子",
    "There are black and white stones. Black plays first, and players take turns placing one stone at a time.":
        "棋子分黑白两色。黑方先下，双方轮流，每次下一子。",
    "Stones cannot move": "落子无悔",
    "Once placed, a stone cannot be moved. It can only be removed when captured.":
        "棋子一旦落下就不能移动，只有被提走时才会离开棋盘。",
    "Liberties": "气",
    "A liberty is an empty intersection directly adjacent to a stone horizontally or vertically. Diagonal intersections do not count.":
        "气是棋子上下左右直接相邻的空交叉点。斜方向的点不算气。",
    "Connected groups": "连接的棋块",
    "Stones of the same color connected horizontally or vertically form a group. All stones in a connected group share their liberties.":
        "同色棋子上下左右相连就组成一块棋。同一块棋中的所有棋子共享它们的气。",
    "Capturing stones": "提子",
    "When a stone or group has no remaining liberties, it is captured and removed from the board.":
        "当一个棋子或一块棋没有气时，就被提掉，从棋盘上拿走。",
    "Atari": "叫吃",
    "A stone or group with only one liberty is in atari. The opponent may capture it on the next move unless it escapes or connects to other stones.":
        "只剩一口气的棋子或棋块处于叫吃状态。除非它逃出或与其他棋子相连，对方下一手就可以把它提掉。",
    "Suicide rule": "禁着点（不能自杀）",
    "You cannot place a stone where your own group would have no liberties, unless the move captures opposing stones and creates liberties.":
        "不能在使自己棋块没有气的地方落子，除非这一手能提掉对方的棋子、从而产生气。",
    "Ko rule": "打劫规则",
    "You cannot immediately make a move that recreates the exact board position from before the opponent's last move.":
        "不能立即下出使棋盘恢复到对方上一手之前局面的一手棋。",
    "Territory": "地域",
    "Players surround empty intersections to claim territory. However, under Chinese rules, territory is not counted separately from living stones when calculating the final score.":
        "双方围住空的交叉点来占地。不过按照中国规则，计算胜负时地域与活棋是一起计算的，不单独计算。",
    "Living groups": "活棋",
    "A group is considered alive if it cannot be captured through reasonable play. A group with two genuine eyes is generally alive because the opponent cannot capture it by filling both eyes without violating the suicide rule. An eye is an empty intersection surrounded by stones of the same color, with the surrounding group connected.":
        "如果一块棋在合理的下法下无法被吃掉，它就是活棋。有两只真眼的棋一般是活的，因为对方无法在不违反禁着点规则的情况下填满两只眼。眼是被同色棋子围住的空交叉点，而且围住它的棋子是连在一起的。",
    "Dead groups": "死棋",
    "A group is dead if it cannot avoid capture through reasonable play. Dead stones are removed during scoring after both players agree on their status.":
        "如果一块棋在合理的下法下无法避免被吃，它就是死棋。终局时双方确认后，死子在计算时被拿掉。",
    "Passing": "停一手（虚着）",
    "A player may pass instead of placing a stone. The game usually ends when both players pass consecutively.":
        "轮到自己时可以不下子而选择停一手。通常双方连续停一手，对局就结束。",
    "Chinese scoring": "中国规则数子法",
    "Each player's score is the total number of intersections occupied by their living stones plus the number of empty intersections surrounded by their stones. The player with the higher score wins.":
        "每一方的得分是自己活棋所占的交叉点数，加上自己围住的空交叉点数。得分高的一方获胜。",
    "Komi": "贴目",
    "White receives bonus points, usually 7.5 points under modern Chinese rules, to compensate for Black playing first. The half-point prevents a tie.":
        "因为黑方先下占便宜，白方会得到补偿，现代中国规则通常为 7.5 目（黑贴 3¾ 子）。半目可以避免和棋。",

    # ---------- Rules course ----------
    "The board": "棋盘",
    "How many intersections does a 19×19 board have?": "19×19 的棋盘一共有多少个交叉点？",
    "Right: 19 × 19 = 361 intersections.": "对：19 × 19 = 361 个交叉点。",
    "Multiply the number of lines across by the number of lines down.": "把横线的数量乘以竖线的数量。",
    "Stones and turns": "棋子与轮流",
    "You are Black, so you go first. Click any intersection to place your stone.": "你执黑，所以你先下。点击任意一个交叉点落子。",
    "White answered with a stone of its own. That's how a game goes: one stone each, taking turns.":
        "白方也下了一子。对局就是这样：双方轮流，每次一子。",
    "Stones don't move": "棋子不能移动",
    "You placed a stone in a bad spot. What can you do?": "你把棋子下在了不好的位置，你能怎么办？",
    "Right: stones never move. Choose each move carefully!": "对：棋子不能移动。每一手都要仔细思考！",
    "Read the rule above again.": "再读一遍上面的规则。",
    "Move it to a better point": "把它移到更好的位置",
    "Nothing: it stays until it is captured": "什么也不能做：它会一直留着，直到被提掉",
    "Take it back next turn": "下一手把它拿回来",
    "Click every liberty of the black stone.": "点击这颗黑子的每一口气。",
    "Right: a stone in the open has four liberties.": "对：在空旷处的一颗棋子有四口气。",
    "Diagonal points are not liberties. Only up, down, left, and right count.": "斜方向的点不是气，只有上下左右才算。",
    "Liberties on the edge": "边上的气",
    "Click every liberty of the black stone in the corner.": "点击角上这颗黑子的每一口气。",
    "Right: in the corner a stone has only two liberties, so it is easier to capture.": "对：角上的棋子只有两口气，所以更容易被吃。",
    "There is nothing beyond the edge of the board.": "棋盘边缘之外什么都没有。",
    "These three black stones are one group. Click all of the group's liberties.": "这三颗黑子是一块棋。点击这块棋所有的气。",
    "Right: the group shares all seven liberties. Connected stones are stronger together.": "对：这块棋共有七口气。连在一起的棋子更强。",
    "Check the empty points next to every stone in the group.": "检查这块棋中每颗棋子旁边的空点。",
    "Capturing a stone": "提一颗子",
    "The white stone has one liberty left. You are Black: capture it!": "这颗白子只剩一口气。你执黑：把它提掉！",
    "Correct! The white stone had no liberties left, so it was captured.": "正确！白子没有气了，所以被提掉了。",
    "Look for the one empty point that touches the white stone.": "找到紧挨着白子的那个空点。",
    "Capturing a group": "提一块棋",
    "Capture both white stones.": "把两颗白子都提掉。",
    "Correct! Both stones shared one last liberty, so they were captured together.": "正确！两颗子共用最后一口气，所以被一起提掉了。",
    "Find the one empty point touching either white stone.": "找到紧挨着任一颗白子的那个空点。",
    "Your black stone is in atari. Save it by giving it more liberties.": "你的黑子被叫吃了。给它增加气，把它救出来。",
    "Saved! Your stones now have three liberties, so White cannot capture them next move.": "救出来了！你的棋子现在有三口气，白方下一手吃不掉它们。",
    "Extend from the stone toward its one empty neighbor.": "从这颗子向它唯一相邻的空点长出去。",
    "No suicide": "不能自杀",
    "Try to play Black at the marked point and see what happens.": "试着把黑子下在标记的点上，看看会怎样。",
    "Not allowed: a stone there would have no liberties and would capture nothing. That's suicide.": "不允许：下在那里的棋子没有气，也提不掉任何子。这是自杀。",
    "Click the marked point inside the white stones.": "点击白子中间那个标记的点。",
    "The exception: capturing": "例外：能提子时",
    "The white stone on the top edge is in atari. Capture it by playing inside White's shape.": "上边的白子被叫吃了。下在白棋的形状里面把它提掉。",
    "Correct! Your stone had no liberties when you placed it, but it captured, so it is allowed.": "正确！你的棋子落下时没有气，但它提了子，所以可以下。",
    "The white stone's last liberty is the point surrounded by white stones.": "白子的最后一口气是被白子围住的那个点。",
    "Ko: capturing back and forth": "劫：来回提子",
    "Capture the white stone in the middle.": "提掉中间的白子。",
    "Correct! But now White could capture your new stone right back, and the board would repeat. The next step shows the rule that stops this.":
        "正确！但现在白方可以马上把你的新子提回去，局面就会重复。下一步会介绍防止这种情况的规则。",
    "The white stone in the middle has one liberty.": "中间的白子只有一口气。",
    "The ko rule": "打劫规则",
    "White just captured your stone at C18 by playing B18. Try to take back at C18.": "白方刚刚下在 B18 提掉了你在 C18 的棋子。试着在 C18 提回来。",
    "Not allowed yet: taking back now would repeat the position. Play elsewhere first, then you may take back.":
        "现在还不能提：马上提回会重复局面。先在别处下一手，然后才可以提回。",
    "Click C18, where your stone was just captured.": "点击 C18，也就是你的棋子刚被提掉的地方。",
    "This 9×9 game is finished. How many empty points has Black surrounded?": "这盘 9×9 的棋已经下完。黑方围住了多少个空点？",
    f"Right: Black surrounds {GAME['black_empty']} empty points.": f"对：黑方围住了 {GAME['black_empty']} 个空点。",
    "Count the empty points on Black's side, row by row.": "一行一行地数黑方那边的空点。",
    "Black has three empty points inside. Play one move that makes two separate eyes.": "黑棋里面有三个空点。下一手，做出两只分开的眼。",
    "Alive! Your group has two eyes, and White can never fill both.": "活了！你的棋有两只眼，白方永远无法把它们都填上。",
    "Play in the middle of the three empty points to split them.": "下在三个空点的中间，把它们分开。",
    "The white group in the corner has only one eye and is surrounded. Is it alive or dead?": "角上的白棋只有一只眼，而且被包围了。它是活棋还是死棋？",
    "Right: with one eye, Black can fill the outside liberties and then the eye. It is dead.": "对：只有一只眼时，黑方可以先紧外气再填眼。它是死棋。",
    "How many eyes does a group need to live?": "一块棋需要几只眼才能活？",
    "Alive": "活棋",
    "Dead": "死棋",
    "When does a game of Go usually end?": "一盘围棋通常什么时候结束？",
    "Right: when both players pass in a row, nothing useful is left to play.": "对：双方连续停一手，说明已经没有有价值的地方可下了。",
    "When the board is full": "棋盘下满的时候",
    "When both players pass in a row": "双方连续停一手的时候",
    "After 100 moves": "下满 100 手以后",
    f"In this finished game Black has {GAME['black_stones']} stones and surrounds {GAME['black_empty']} empty points. What is Black's score?":
        f"这盘下完的棋中，黑方有 {GAME['black_stones']} 颗子，围住了 {GAME['black_empty']} 个空点。黑方得多少分？",
    f"Right: {GAME['black_stones']} + {GAME['black_empty']} = {GAME['black']}.": f"对：{GAME['black_stones']} + {GAME['black_empty']} = {GAME['black']}。",
    "Add Black's stones and Black's empty points.": "把黑方的子数和黑方的空点数加起来。",
    f"Black plays first, which is an advantage, so White receives bonus points called komi: usually {KOMI} under modern Chinese rules. The half point means there can be no tie.":
        f"黑方先下占便宜，所以白方会得到补偿，叫做贴目：现代中国规则通常为 {KOMI} 目。半目让对局不会出现和棋。",
    f"Black scores {GAME['black']} and White scores {GAME['white']}. With {KOMI} komi, who wins?":
        f"黑方得 {GAME['black']} 分，白方得 {GAME['white']} 分。贴 {KOMI} 目后，谁赢？",
    f"Right: White has {GAME['white']} + {KOMI} = {GAME['white'] + KOMI}, so White wins by {WHITE_MARGIN}.":
        f"对：白方有 {GAME['white']} + {KOMI} = {GAME['white'] + KOMI}，所以白方赢 {WHITE_MARGIN} 目。",
    "Add the komi to White's score, then compare.": "把贴目加到白方的得分上，再比较。",
    f"Black by {GAME['black'] - GAME['white']}": f"黑方赢 {GAME['black'] - GAME['white']} 目",
    f"White by {WHITE_MARGIN}": f"白方赢 {WHITE_MARGIN} 目",
    "It's a tie": "和棋",

    # ---------- 死活题 categories ----------
    "Capture": "吃子",
    "Every stone needs liberties: the empty points right above, below, left and right of it. Stones touching along a line form one group and share their liberties. A group with only one liberty left is in atari. Fill that last liberty and the whole group is captured.":
        "每颗棋子都需要气：它上下左右紧挨着的空点。沿直线相连的棋子组成一块，共享它们的气。只剩一口气的棋处于叫吃状态。填上最后一口气，整块棋就被提掉。",
    "You filled the last liberty, so the stones were captured and removed.": "你填上了最后一口气，所以这些棋子被提掉了。",
    "Escape atari": "逃子",
    "Your marked stones are in atari: they have only one liberty left, and White will capture them next move. Save them by adding a stone that gives the group more liberties, or by capturing a White stone that is surrounding them.":
        "你被标记的棋子被叫吃了：只剩一口气，白方下一手就会吃掉它们。可以长出一子增加气，或者吃掉包围它们的白子，把它们救出来。",
    "Your group now has enough liberties that White cannot capture it.": "你的棋现在有足够的气，白方吃不掉它了。",
    "Ladder": "征子",
    "A ladder chases a group with two liberties. Each move puts it back in atari from the side that pushes it toward the edge or toward your stones. It zigzags across the board until the group runs out of liberties.":
        "征子是追吃一块只有两口气的棋。每一手都从一侧叫吃，把它赶向棋盘边缘或你的棋子。它会在棋盘上曲折前进，直到没有气为止。",
    "The ladder worked: every atari pushed the stones until they had nowhere to go.": "征子成功：每一次叫吃都把棋子赶得无路可逃。",
    "Net": "枷吃",
    "Sometimes a ladder fails because a stone of the opponent's is in the way. A net doesn't chase. It plays a loose move that surrounds the stone from a distance, so every escape route is already blocked.":
        "有时因为路上有对方的棋子（引征），征子会失败。枷吃不追赶，而是从远处松松地把棋子罩住，所有的逃路都已经被封住。",
    "The net closed every escape route, so the stones could not get out.": "枷封住了所有逃路，棋子逃不出去。",
    "Snapback": "倒扑",
    "In a snapback you deliberately put a stone where it can be captured. When the opponent captures it, their group is left with just one liberty: the point where your stone was. Play there again and you capture the whole group.":
        "倒扑是故意把一颗子下在会被吃掉的地方。对方提掉它之后，他的棋只剩一口气，就是你的子原来的位置。你再下在那里，就能吃掉整块棋。",
    "Snapback! Your sacrificed stone came back and captured more stones.": "倒扑！你弃掉的子换来了吃更多的子。",
    "False eye": "假眼",
    "A group needs two separate eyes to live. An eye is false if the stones around it are not connected, because the opponent can cut them and capture part of the group. Look for the point that cuts the stones around an eye.":
        "一块棋需要两只分开的眼才能活。如果围住眼的棋子没有连在一起，这只眼就是假眼，因为对方可以把它们切断并吃掉一部分。找出能切断眼周围棋子的那个点。",
    "Your cut made the eye false, so White can no longer make two real eyes.": "你的断让这只眼变成了假眼，白方再也做不出两只真眼。",
    "Eye-shape vital point": "眼形要点",
    "Whether a group lives often depends on the shape of its eye space. Inside each shape there is a vital point: the point that splits the space into two eyes. If the owner plays there, the group lives; if the opponent plays there first, it dies. The same point is vital for both sides.":
        "一块棋能否做活，往往取决于眼位的形状。每种形状里都有一个要点：能把眼位分成两只眼的那个点。自己先下在那里就能活，被对方先下就会死。这个点对双方都是要点。",
    "You found the vital point of the eye shape.": "你找到了这个眼形的要点。",
    "Capturing race": "对杀",
    "In a capturing race two groups touch and neither can escape. The one that runs out of liberties first is captured. Count each group's liberties, then fill the opponent's outside liberties first.":
        "对杀时两块棋相互接触，谁都逃不出去。先没有气的一方被吃掉。数清双方的气，然后先紧对方的外气。",
    "You filled White's liberties first and won the race.": "你先紧完了白方的气，赢得了对杀。",
    "Classical: Gokyo Shumyo": "古典：棋经众妙",
    "This problem comes from Gokyo Shumyo (1812), a classic collection still used to train strong amateurs. There is no hint about the type: read the position, decide whether Black should live, kill, or win a fight, and look for the move that makes it work. Think through White's best reply before you play.":
        "这道题出自《棋经众妙》（1812 年），这部经典题集至今仍用来训练业余高手。这里不提示题型：请先判断局面，决定黑方应该做活、杀棋还是赢得战斗，再找出成立的那一手。落子前先想好白方最强的应对。",
    "That's the classic solution.": "这就是古典的正解。",
    "Classical: Xuanxuan Qijing": "古典：玄玄棋经",
    "This problem comes from Xuanxuan Qijing (1349), one of the oldest and most famous Chinese Go books. Its problems are dan level and often need a surprising first move, like a sacrifice or a placement. Read the whole sequence, including White's strongest answers, before you play.":
        "这道题出自《玄玄棋经》（1349 年），中国最古老、最著名的棋书之一。它的题目是段位水平，常常需要出人意料的第一手，比如弃子或点。落子前请把整个变化读清楚，包括白方最强的应对。",
    "That's the solution from Xuanxuan Qijing.": "这就是《玄玄棋经》的正解。",
    "Black to capture the marked stones": "黑先，吃掉标记的棋子",
    "Black to save the marked stones": "黑先，救出标记的棋子",
    "Black to live": "黑先活",
    "Black to kill": "黑先杀",
    "Black to win the capturing race": "黑先，赢得对杀",
    "Black to play": "黑先",

    # ---------- Why a wrong 死活题 move fails ----------
    "{point} doesn't touch White's stones": "{point} 没有碰到白棋",
    "{point} only fills your own liberty": "{point} 只是紧了自己的一口气",
    "{point} captures, but it isn't the key move": "{point} 虽然提了子，但不是要点",
    "{point} puts White in atari, but White has an answer": "{point} 打吃了白棋，但白棋有应手",
    "{point} takes a liberty, but White still has {count}": "{point} 紧了一口气，但白棋还有 {count} 口气",
    "{move}, so White answers at {point} (red dot).": "{move}，所以白棋应在 {point}（红点）。",
    "{move}, so White (KataGo) answers at {point} (red dot).": "{move}，所以白棋（KataGo）应在 {point}（红点）。",
    "This isn't the solution, and the book doesn't show White's answer.": "这不是正解，原书也没有给出白棋的应法。",
    "This doesn't solve it yet: look for the move that works right now.": "这一步还解决不了问题：找一步现在就能成功的棋。",
    "Now your stones at {point} can't be saved.": "现在你在 {point} 的棋救不回来了。",
    "Now your stones at {point} are in atari.": "现在你在 {point} 的棋被打吃了。",
    "Now your stones at {point} have only {count} liberties.": "现在你在 {point} 的棋只剩 {count} 口气。",
    "White captures {count} of your stones.": "白棋提掉了你 {count} 个子。",
    "The marked stones connect to other White stones and escape.": "标记的子和其他白子连上，逃掉了。",
    "The marked stones now have {count} liberties and escape.": "标记的子现在有 {count} 口气，逃掉了。",
    "The marked stones escape.": "标记的子逃掉了。",
    "Your marked stones are captured.": "你标记的子被提掉了。",
    "Your marked stones are still in atari.": "你标记的子还在被打吃。",
    "Your marked stones have only {count} liberties and can't get away.": "你标记的子只有 {count} 口气，逃不掉。",
    "White has {white} liberties and you have {black}, so White wins the race.": "白棋有 {white} 口气，你只有 {black} 口气，所以白棋赢了对杀。",
    "White wins the capturing race.": "白棋赢了对杀。",
    "White now has two eyes and lives.": "白棋现在有两只眼，活了。",
    "White can now make two eyes and lives.": "白棋现在能做出两只眼，活了。",
    "White took your vital point, so you can make only one eye.": "白棋占了你的要点，你只能做出一只眼。",
    "Your group can no longer make two eyes.": "你这块棋做不出两只眼了。",
    "White's stones now have {count} liberties and are safe.": "白棋现在有 {count} 口气，安全了。",
    "White's stones are now safe.": "白棋现在安全了。",
    "White comes out ahead.": "结果对白棋有利。",

    # ---------- Question robot ----------
    "Please type a question.": "请输入一个问题。",
    "Please keep your question under {count} characters.": "问题请少于 {count} 个字。",
    "You've asked a lot of questions this hour. Please try again later.": "这一小时你问了很多问题，请稍后再试。",
    "The helper robot isn't set up yet.": "问答机器人还没有设置好。",
    "The helper robot's key isn't working.": "问答机器人的密钥无效。",
    "The helper robot is busy. Please ask again in a minute.": "问答机器人有点忙，请一分钟后再问。",
    "The helper robot can't be reached right now. Please try again.": "现在连不上问答机器人，请再试一次。",
    "The helper robot can't answer that. Try asking about Go.": "问答机器人不能回答这个问题。试试问围棋的问题吧。",
    # ---------- Techniques course ----------
    "Eyes: making and destroying them": "做眼与破眼",
    "Ladder": "征子",
    "Net": "枷吃",
    "Snapback": "倒扑",
    "Capturing race": "对杀",
    "What is an eye?": "什么是眼？",
    "An eye is an empty point completely surrounded by one group's stones. The opponent can never play there, because a stone there would have no liberties.":
        "眼是被一块棋完全围住的空点。对方永远不能下在那里，因为下在那里的棋子没有气。",
    "This black group has two eyes. Click both of them.": "这块黑棋有两只眼，把它们都点出来。",
    "Right! These two empty points are the group's eyes.": "对！这两个空点就是这块棋的眼。",
    "Look for the empty points inside the black group.": "找找黑棋里面的空点。",
    "Yes, that's an eye.": "对，这是一只眼。",
    "One eye is not enough": "一只眼不够",
    "A group with only one eye can be captured. First fill all its outside liberties. Then the eye is its last liberty, and you may play there because your stone captures the whole group.":
        "只有一只眼的棋可以被吃掉。先把它外面的气全部紧完，这时眼就是它最后一口气，你可以下进去，因为这一手能提掉整块棋。",
    "The white group's outside liberties are already filled. Capture it by playing in its eye.": "白棋外面的气已经紧完了。下在它的眼里把它提掉。",
    "Captured! With only one eye, the group had no way to survive.": "提掉了！只有一只眼，这块棋没法活。",
    "The eye is the white group's last liberty.": "眼是白棋最后一口气。",
    "Two eyes live": "两只眼是活棋",
    "A group with two separate eyes can never be captured: you would have to fill both eyes, but each one is a point where your stone has no liberties and captures nothing.":
        "有两只分开的眼的棋永远不会被吃：要吃它就得把两只眼都填上，但每只眼都是你下进去没有气、也提不了子的地方。",
    "Try to play in one of the white group's eyes.": "试着下在白棋的一只眼里。",
    "Not allowed: that would be suicide. A group with two real eyes is alive forever.": "不允许：那是自杀。有两只真眼的棋永远是活的。",
    "Click the marked eye.": "点击标记的那只眼。",
    "Making two eyes": "做出两只眼",
    "To live, a group must split its eye space into two separate eyes. In a row of three empty points (straight three), the middle point is the vital point: playing there splits the space into two eyes. The shading shows the eye space, and the line under the board tells you whether the group is alive.":
        "要做活，必须把眼位分成两只分开的眼。三个空点连成一排（直三）时，中间那一点就是要点：下在那里就能把眼位分成两只眼。阴影表示眼位，棋盘下面的提示会告诉你这块棋是否活了。",
    "Black to live: make two eyes.": "黑先活：做出两只眼。",
    "Alive! The middle point split the space into two separate eyes.": "活了！中间这一手把眼位分成了两只眼。",
    "Destroying eyes": "破眼",
    "To kill, take the vital point yourself. If White cannot split its space into two eyes, White is dead. The same point is vital for both sides: whoever plays there first decides life or death.":
        "要杀棋，就自己先占要点。白棋分不出两只眼，就是死棋。这个点对双方都是要点：谁先下在那里，谁就决定了死活。",
    "Black to kill: take the vital point of White's straight three.": "黑先杀：占住白棋直三的要点。",
    "Killed! White's space can now make only one eye.": "杀死了！白棋的眼位现在只能做出一只眼。",
    "False eyes": "假眼",
    "An eye only counts if the stones around it are connected. Here one white stone touches the rest only through the eye itself, so that eye is false: Black can capture the stone and the eye disappears.":
        "只有周围的棋子连在一起时，眼才算数。这里有一颗白子只能通过那只眼和其他白子相连，所以那是假眼：黑棋可以把那颗子提掉，眼就没了。",
    "This white group has a real eye and a false eye. Click the false eye.": "这块白棋有一只真眼和一只假眼。点出假眼。",
    "Right! That eye depends on a white stone that is not connected to the group.": "对！这只眼依赖一颗没有和整块棋连上的白子。",
    "Find the eye next to a white stone that is cut off by black stones.": "找到旁边有一颗被黑子切断的白子的那只眼。",
    "Yes, that's the false eye.": "对，这是假眼。",
    "Breaking a false eye": "破掉假眼",
    "Play in the false eye to capture the stone that is not connected. Then White has only one real eye left.": "下在假眼里，提掉那颗没有连上的白子。这样白棋就只剩一只真眼了。",
    "Capture the marked white stone by playing in the false eye.": "下在假眼里，提掉标记的白子。",
    "Captured! Now White has only one real eye, so the whole group is dead.": "提掉了！现在白棋只有一只真眼，整块棋都死了。",
    "The marked stone's only liberty is the false eye.": "标记的白子唯一的气就是那只假眼。",
    "Bent three": "曲三",
    "When three empty points make a corner shape (bent three), the vital point is the corner of the bend.": "三个空点拐了一个弯（曲三）时，要点就在拐角处。",
    "Black to kill: find the vital point of White's bent three.": "黑先杀：找到白棋曲三的要点。",
    "Killed! The bend was the vital point.": "杀死了！拐角就是要点。",
    "Square four is dead": "方四是死棋",
    "Some shapes cannot make two eyes even if the owner plays first. In a square of four points, every point touches only two others, so any move leaves one eye.":
        "有些形状即使自己先下也做不出两只眼。方四的每个点只和另外两个点相邻，所以不管下在哪里都只剩一只眼。",
    "White's eye space is a square of four points. Is the white group alive or dead?": "白棋的眼位是四个点组成的方块。白棋是活棋还是死棋？",
    "Right: square four is dead, even if White plays first.": "对：方四是死棋，白棋先下也活不了。",
    "Try to imagine White's move: can any point split the square into two eyes?": "想象白棋下一手：有没有哪个点能把方块分成两只眼？",
    "Straight four is alive": "直四是活棋",
    "A row of four points has two vital points. If Black takes one, White takes the other and still makes two eyes, so straight four is alive without another move.":
        "四个点连成一排有两个要点。黑棋占一个，白棋就占另一个，仍然能做出两只眼，所以直四不用再补也是活棋。",
    "White's eye space is a straight row of four points. Is the white group alive or dead?": "白棋的眼位是四个点连成的一排。白棋是活棋还是死棋？",
    "Right: straight four is alive. Black cannot take both vital points.": "对：直四是活棋。黑棋不可能同时占到两个要点。",
    "Count how many points could split the row into two eyes.": "数一数有几个点能把这一排分成两只眼。",
    "Yes": "是",
    "No": "否",
    "Pyramid four": "丁四",
    "In a T shape of four points (pyramid four), the vital point is the center, which touches the other three.": "四个点组成 T 字形（丁四）时，要点是和另外三个点都相邻的中心点。",
    "Black to kill White's pyramid four.": "黑先杀白棋的丁四。",
    "Killed! The center of the pyramid was the vital point.": "杀死了！丁四的中心就是要点。",
    "Bulky five": "刀把五",
    "Bulky five is a square of four with one extra point. Its vital point is where the square meets the extra point. After you take it, White may fight back; keep answering until White cannot make two eyes.":
        "刀把五是方四再多一个点。它的要点在方块和多出来的那个点相接的地方。你占住要点后，白棋可能反抗；继续应对，直到白棋做不出两只眼。",
    "Black to kill White's bulky five.": "黑先杀白棋的刀把五。",
    "Killed! You found the vital point and answered White's try.": "杀死了！你找到了要点，还应对了白棋的反抗。",
    "The ladder": "征子",
    "A ladder captures a stone with two liberties. Put it in atari from the side that pushes it toward your own stones or the edge, so each escape gives it only two liberties again. It zigzags until it runs out of room.":
        "征子用来吃只有两口气的棋子。从把它赶向你的棋子或棋盘边的那一侧叫吃，让它每次逃跑后又只有两口气。它会曲折前进，直到无路可逃。",
    "Black to capture the marked stone with a ladder. Keep giving atari.": "黑棋用征子吃掉标记的白子。不停地叫吃。",
    "Captured! The ladder chased the stone into the corner.": "吃掉了！征子把白子赶进了角里。",
    "Ladder breakers": "引征",
    "Before starting a ladder, look along its path. If the opponent has a stone on that path (a ladder breaker), the escaping stones connect to it and gain liberties, and the ladder fails.":
        "征子之前，先看看它的路线。如果路线上有对方的棋子（引征），逃跑的棋子会和它连上、增加气，征子就失败了。",
    "There is now a white stone at A17, on the ladder's path. Does the ladder still work?": "现在 A17 有一颗白子，正好在征子的路线上。征子还能成立吗？",
    "Right: the white stone breaks the ladder. Look for another way, like a net.": "对：这颗白子让征子不成立。要找别的办法，比如枷吃。",
    "Follow the ladder's zigzag toward the corner: does it reach the white stone?": "顺着征子的曲折路线往角上看：会碰到那颗白子吗？",
    "The net": "枷吃",
    "When a ladder fails, try a net: a loose move one step away that covers both escape routes. Whichever way the stone runs, you can answer and it stays trapped.":
        "征子不成立时，试试枷吃：在离一步远的地方松松地罩住，同时挡住两条逃路。不管它往哪里跑，你都能应对，让它逃不出去。",
    "The ladder does not work here because of a white stone. Capture the marked stones with a net.": "这里因为有一颗白子，征子不成立。用枷吃掉标记的白子。",
    "Captured! The net covered every escape route.": "吃掉了！枷挡住了所有逃路。",
    "Sometimes you should put a stone where it can be captured. If capturing it leaves the opponent's group with only one liberty (the point where your stone was), you play there again and capture more stones.":
        "有时你应该把棋子下在会被吃掉的地方。如果对方提掉它以后，自己的棋只剩一口气（就是你那颗子原来的位置），你再下回去就能吃掉更多的子。",
    "Throw in a stone that White must capture, then take back more.": "扑入一颗白棋必须提的子，然后吃回更多。",
    "Snapback! Your sacrificed stone came back and captured the group.": "倒扑！你弃掉的子吃回了整块棋。",
    "When two groups touch and neither has eyes, the one with fewer liberties dies. Count the liberties of both groups. Fill the opponent's outside liberties first, and keep your own; never fill a liberty you share.":
        "两块棋紧挨着、都没有眼时，气少的一方会死。先数清双方的气。先紧对方的外气，保住自己的气；不要先紧双方共有的公气。",
    "Black to win the capturing race. Count the liberties first.": "黑先赢得对杀。先数清气。",
    "You won the race by filling White's outside liberties first.": "你先紧完了白棋的外气，赢得了对杀。",

    # ---------- Live help ----------
    "✅ Your group is alive: it has two real eyes.": "✅ 你的棋活了：有两只真眼。",
    "❌ Your group is dead: it cannot make two eyes.": "❌ 你的棋死了：做不出两只眼。",
    "⚠️ Not settled yet: your group lives only if you play the vital point first.": "⚠️ 还没有定型：只有你先占要点才能活。",
    "✅ White's group is alive.": "✅ 白棋活了。",
    "❌ White's group is dead: it cannot make two eyes.": "❌ 白棋死了：做不出两只眼。",
    "⚠️ Not settled yet: whoever plays the vital point first decides.": "⚠️ 还没有定型：谁先占要点谁就决定死活。",
    "Eye space: {shape} ({size} points).": "眼位：{shape}（{size} 个点）。",
    "one point": "一个点",
    "two points": "两个点",
    "straight three": "直三",
    "bent three": "曲三",
    "straight four": "直四",
    "square four": "方四",
    "pyramid four": "丁四",
    "bent four": "曲四",
    "flower five": "梅花五",
    "bulky five": "刀把五",
    "five points": "五个点",
    "{size} points": "{size} 个点",
    "{count} separate eyes": "{count} 只分开的眼",
    "{count} separate areas": "{count} 块分开的空地",
    "Eye space: {shape}.": "眼位：{shape}。",

    # ---------- Joseki ----------
    "Star point": "星位",
    "Small point": "小目",
    "3-3 point": "三三",
    "5-3 point": "目外",
    "The 5-3 point is far from the edge on one side and aims at influence. It leaves the corner open, so the opponent usually takes the corner while the 5-3 player builds a wall.":
        "目外一边离边较远，着眼于外势。它没有守住角，所以对方通常会去拿角，而下目外的一方则筑起厚势。",
    "The star point (4-4) takes the corner in one move and faces both sides and the center. It is fast, but it leaves the 3-3 point open, so the opponent can still invade the corner.":
        "星位一手就占住了角，同时面向两边和中央。它很快，但三三还空着，对方仍然可以点角。",
    "The small point (3-4) holds the corner more firmly than the star point and leans toward one side. The opponent usually approaches from the open side.":
        "小目比星位更牢地守住角，并偏向一边。对方通常从开放的那一边挂角。",
    "The 3-3 point makes the corner safe at once, but it is low: the opponent can build a wall outside it.":
        "三三马上把角守稳，但位置低：对方可以在外面筑起厚势。",
    "No such joseki.": "没有这个定式。",

    # ---------- Messages ----------
    "That point is off the board.": "那个点在棋盘外面。",
    "Ko: you cannot take back right away. Play somewhere else first.": "打劫：不能马上提回，请先在别处下一手。",
    "That point already has a stone on it.": "那个点上已经有棋子了。",
    "Suicide: your stone would have no liberties.": "禁着点：你的棋子下在那里会没有气。",
    "Yes, that's a liberty.": "对，那是一口气。",
    "Try again. {hint}": "再试一次。{hint}",
    "Not quite. {hint}": "不太对。{hint}",
    "{number} is played at {first} (after the capture)": "{number} 下在 {first} 处（提子之后）",
    "Your move.": "轮到你了。",
    "White passed. Pass too to end the game and count.": "白方停了一手。你也停一手就可以结束对局并计算胜负。",
    "White resigned. You win!": "白方认输。你赢了！",
    "Both players passed. {score}": "双方都停了一手。{score}",
    "You can count the game after move {count}.": "第 {count} 手以后才能数子结束。",
    "Counted at move {count}. {score}": "第 {count} 手数子结束。{score}",
    "The game is a tie.": "和棋。",
    "Black (you) wins by {points} points.": "黑方（你）赢 {points} 目。",
    "White (the AI) wins by {points} points.": "白方（AI）赢 {points} 目。",
    "The game is about even.": "局面大致均势。",
    "You (Black) lead by about {points} points.": "你（黑方）大约领先 {points} 目。",
    "White leads by about {points} points.": "白方大约领先 {points} 目。",
    "{summary} Your chance of winning: about {chance}%. (Komi of 7.5 is counted.)": "{summary}你的胜率：约 {chance}%。（已计入 7.5 目贴目。）",
    "Usernames are 3–20 letters, numbers, or underscores.": "用户名需要 3–20 个字母、数字或下划线。",
    "Passwords need at least {count} characters.": "密码至少需要 {count} 个字符。",
    "That username is taken. Please choose another.": "这个用户名已被使用，请换一个。",
    "Wrong username or password.": "用户名或密码错误。",
    "That game was not found.": "找不到这盘棋。",
    "Please log in first.": "请先登录。",
    "No such lesson.": "没有这一课。",
    "No such problem.": "没有这道题。",
    "No such level.": "没有这个级别。",
    "No such category.": "没有这个题型。",
    "It is not Black's turn.": "现在不是黑方下。",
    "Names can be at most {count} characters.": "名字最多 {count} 个字符。",
    "Please choose one of the gender options.": "请从性别选项中选择一个。",
    "Please enter a real date of birth.": "请输入真实的出生日期。",
    "Photos can be at most 2 MB.": "照片最大 2 MB。",
    "Please choose a level from 9 kyu to 9 dan.": "请选择 9级 到 9段 之间的级别。",
    "Please choose a PNG, JPEG, GIF, or WebP image.": "请选择 PNG、JPEG、GIF 或 WebP 格式的图片。",
    "Your pet doesn't know that food.": "你的宠物不认识这种食物。",
    "I can't eat anymore.": "我吃不下了。",
    "Not enough coins. Solve problems or play a game to earn more.": "金币不够了。做题或下一盘棋就能赚更多。",
    "Your pet doesn't know that game.": "你的宠物不会玩这个。",
    "Pet names can be at most {count} characters.": "宠物名字最多 {count} 个字符。",
    "KataGo is not installed on this computer.": "这台电脑上没有安装 KataGo。",
    "KataGo stopped unexpectedly.": "KataGo 意外停止了。",
    # Plain-language rule lessons
    "Go is played on a board of lines. A full board has 19 lines across and 19 lines down. You put stones where the lines cross, not inside the squares.":
        "围棋下在一块画满线的棋盘上。完整的棋盘横 19 条线、竖 19 条线。棋子放在线的交叉点上，不放在格子里。",
    "Every point you surround on this board counts at the end, so this is the space you are playing for.":
        "最后你围住的每一个点都算数，所以整块棋盘就是双方争夺的地方。",
    "One player has the black stones, and the other has the white stones. Black goes first. Then you take turns, one stone each time.":
        "一方拿黑子，另一方拿白子。黑棋先下。然后双方轮流，每次下一颗。",
    "Each turn is only one stone, so making every stone do something useful is how you get ahead.":
        "每次只能下一颗子，所以让每颗子都发挥作用，你就能领先。",
    "Once you put a stone down, it stays there. It never slides or jumps. The only way it leaves the board is by being captured.":
        "棋子一旦放下就不会动。它不会滑走，也不会跳走。它离开棋盘的唯一方式是被吃掉。",
    "You can't fix a bad move later, so think before you place a stone.":
        "下错了不能挪，所以落子之前先想一想。",
    "The empty points right next to a stone, up, down, left, and right, are its liberties. Think of them as its breathing room. Diagonal points do not count.":
        "紧挨着一颗棋子的上、下、左、右的空点，就是它的“气”。可以把气想成它呼吸的空间。斜对角的点不算。",
    "A stone with no liberties is captured. Counting liberties tells you which stones are in danger.":
        "没有气的棋子会被吃掉。数一数气，就知道哪些棋子有危险。",
    "The edge of the board cuts off breathing room. A stone on the side has only 3 liberties. A stone in the corner has only 2.":
        "棋盘的边会挡住气。边上的一颗子只有 3 口气。角上的一颗子只有 2 口气。",
    "Stones near the edge are easier to capture, so be careful there, and push your opponent's stones toward it.":
        "靠近边的棋子更容易被吃，所以在那里要小心，也可以把对方的棋子往边上赶。",
    "Stones of the same color that touch along a line, not diagonally, are connected. They become one group and share all their liberties.":
        "同一种颜色、沿着线紧挨着的棋子是连在一起的（斜着不算）。它们成为一块棋，共用所有的气。",
    "Connected stones are harder to capture, so keeping your stones together makes them strong.":
        "连在一起的棋子更难被吃，所以让你的棋子连起来，它们就更强。",
    "When you fill a stone's last liberty, it is captured. You take it off the board.":
        "当你堵住一颗子的最后一口气，它就被吃掉了。把它从棋盘上拿走。",
    "Capturing stones breaks your opponent's walls and opens up space for you.":
        "吃掉对方的棋子，能打破对方的墙，给你留出更多的地方。",
    "A group is captured all at once. When its last shared liberty is filled, every stone in it comes off the board.":
        "一块棋是一起被吃掉的。当它们共有的最后一口气被堵住，这块棋的所有棋子都会被拿走。",
    "One move can capture many stones, so watch the liberties of whole groups, not just single stones.":
        "一步棋就能吃掉很多子，所以要看整块棋的气，而不只是看一颗子。",
    "When a stone or group has only one liberty left, it is in atari. Your opponent can capture it on the next move. To save it, give it more liberties by extending or connecting.":
        "当一颗子或一块棋只剩一口气时，就叫“叫吃”。对方下一步就能吃掉它。想救它，就长出去或者连起来，让它有更多的气。",
    "Spotting atari early, yours or your opponent's, is the quickest way to win stones or save them.":
        "早点发现叫吃，不管是你的还是对方的，是吃子或救子最快的办法。",
    "You can't place a stone where it would have no liberties right away. That is called suicide, and it isn't allowed.":
        "你不能把棋子下在一放下就没有气的地方。这叫“自杀”，是不允许的。",
    "Points that your opponent has completely surrounded are off limits to you. This is what makes eyes work later.":
        "被对方完全围住的点，你不能下。后面学的“眼”就是靠这条规则。",
    "There is one exception. If your stone captures something, it is allowed, even inside your opponent's shape. The captured stones leave empty points, and those become your liberties.":
        "有一个例外。如果你的子能吃掉对方的子，就可以下，即使是在对方的形状里面。被吃掉的子留下空点，这些空点就成了你的气。",
    "Before giving up on a point, check whether playing there would capture something.":
        "放弃一个点之前，先看看下在那里能不能吃掉对方的子。",
    "Sometimes the two players could capture one stone back and forth, again and again. This shape is called ko.":
        "有时候双方可以来回互相吃一颗子，一次又一次。这种形状叫“劫”。",
    "Ko comes up in real games. The next lesson shows the rule that settles it.":
        "劫在实战中经常出现。下一课会讲解决它的规则。",
    "In a ko, you can't take back right away. First you must play somewhere else. This is called a ko threat. After your opponent answers it, you may take back.":
        "打劫时，你不能马上提回来。你必须先在别处下一步，这叫“劫材”。等对方应了之后，你才可以提回来。",
    "A good ko threat forces your opponent to answer, and that wins you the chance to take back.":
        "好的劫材会逼对方去应，这样你就赢得了提回来的机会。",
    "Empty points that only your stones surround are your territory. At the end of the game, your territory and your stones on the board are counted together.":
        "只被你的棋子围住的空点，就是你的地盘。对局结束时，你的地盘和你在棋盘上的棋子一起计算。",
    "This is how you win Go: whoever surrounds more of the board wins.":
        "这就是围棋赢的方法：谁围住的地方多，谁就赢。",
    "A group with two separate eyes can never be captured. An eye is an empty point surrounded by your group. Your opponent can't fill both eyes, because each move would be suicide.":
        "有两只分开的眼的一块棋永远不会被吃。眼就是被你这块棋围住的空点。对方填不满两只眼，因为每一步都是自杀。",
    "Living groups keep their territory. Making two eyes is how you keep your stones safe.":
        "活棋能保住它的地盘。做出两只眼，就能保护你的棋子。",
    "A group that can't make two eyes will be captured sooner or later. It is called dead. At the end of the game, dead stones are taken off the board without playing it out.":
        "做不出两只眼的棋，迟早会被吃掉，这叫“死棋”。对局结束时，死子不用真的去吃，直接从棋盘上拿走。",
    "Don't waste moves on a group that is already dead, and don't let your own groups die.":
        "不要在已经死了的棋上浪费步数，也别让自己的棋死掉。",
    "If there is nothing useful left to play, you can pass instead of placing a stone. When both players pass, one after the other, the game ends.":
        "如果没有什么有用的棋可下，你可以停一手，不放棋子。双方接连停一手，对局就结束了。",
    "Passing when the borders are closed ends the game, so the points can be counted.":
        "边界都封好时停一手，对局就结束，可以开始数子了。",
    "To score, count your stones on the board plus the empty points you surround. The player with more points wins.":
        "数子的方法：数一数你在棋盘上的棋子，再加上你围住的空点。分数多的一方获胜。",
    "Every stone and every surrounded point counts, so build territory and keep your stones alive.":
        "每一颗子、每一个围住的点都算分，所以要多围地，并保住你的棋子。",
    "Black goes first, which is an advantage. To make it fair, White gets 7.5 extra points, called komi. The half point means there is never a tie.":
        "黑棋先下，有优势。为了公平，白棋多得 7.5 目，叫“贴目”。那半目让比赛永远不会平局。",
    "When you count a game, always add komi to White's score before deciding who won.":
        "数子的时候，先把贴目加到白棋的分数上，再判断谁赢。",
    # Rule animations (gomind/demos.py)
    "This is a full Go board: 19 lines across and 19 lines down.":
        "这是一块完整的围棋棋盘：横 19 条线，竖 19 条线。",
    "Stones are placed on the intersections, where two lines cross, not inside the squares.":
        "棋子放在两条线交叉的点上，而不是放在格子里面。",
    "The small dots are star points. They are only landmarks to help you find your way around.":
        "棋盘上的小黑点叫“星位”。它们只是帮你认位置的标记。",
    "A game starts with an empty board.":
        "一盘棋从空棋盘开始。",
    "Black always plays first.":
        "黑棋总是先下。",
    "Then White places one stone.":
        "然后白棋下一颗子。",
    "Then Black again.":
        "然后又轮到黑棋。",
    "One stone each, taking turns, for the whole game.":
        "一人一颗，轮流落子，整盘棋都是这样。",
    "Black places a stone. It will stay right here.":
        "黑棋放下一颗子。它会一直待在这里。",
    "White plays next to it. The black stone cannot slide away.":
        "白棋下在它旁边。黑子不能挪开。",
    "When White fills the last empty point around it, the black stone is captured. That is the only way a stone ever leaves the board.":
        "当白棋堵住它周围最后一个空点时，黑子就被吃掉了。这是棋子离开棋盘的唯一方式。",
    "This black stone has 4 liberties, shown as green dots: the empty points directly up, down, left, and right.":
        "这颗黑子有 4 口气，用绿点表示：就是它正上、正下、正左、正右的空点。",
    "Diagonal points are not liberties. Only straight lines count.":
        "斜对角的点不是气。只有直线相连的才算。",
    "White plays on one liberty. Now Black has 3.":
        "白棋占了一口气。现在黑棋还有 3 口。",
    "2 liberties left.":
        "还剩 2 口气。",
    "Only 1 left. One more white stone would capture it.":
        "只剩 1 口了。白棋再下一颗就能吃掉它。",
    "On the edge, a stone has only 3 liberties. There is nothing beyond the edge.":
        "在边上，一颗子只有 3 口气。边线外面什么都没有。",
    "In the corner, a stone has only 2 liberties, so it is the easiest to capture.":
        "在角上，一颗子只有 2 口气，所以最容易被吃。",
    "Away from the edge, a stone has all 4.":
        "离开边线，一颗子就有完整的 4 口气。",
    "One stone has 4 liberties.":
        "一颗子有 4 口气。",
    "Add a stone right next to it. Now they are one group and share 6 liberties.":
        "紧挨着再放一颗。现在它们连成一块，共有 6 口气。",
    "Three connected stones share 7 liberties. Connected stones are stronger together.":
        "三颗连在一起的子共有 7 口气。连在一起的棋子更强。",
    "This new stone touches the group only diagonally, so it is not part of it. The group still has 7 liberties.":
        "这颗新子只是斜着碰到这块棋，所以不算连在一起。这块棋还是 7 口气。",
    "This white stone has 4 liberties.":
        "这颗白子有 4 口气。",
    "Black takes them away one by one.":
        "黑棋把气一口一口地堵住。",
    "Now White has only 1 liberty left.":
        "现在白棋只剩 1 口气。",
    "Black fills the last liberty. The white stone has none left, so it is captured and taken off the board.":
        "黑棋堵住最后一口气。白子没有气了，于是被吃掉，从棋盘上拿走。",
    "These two white stones are one group. They share 6 liberties.":
        "这两颗白子连成一块，共有 6 口气。",
    "Black fills the group's liberties one by one.":
        "黑棋把这块棋的气一口一口地堵住。",
    "One liberty is left for the whole group.":
        "整块棋只剩 1 口气了。",
    "Black fills the last shared liberty, and both stones are captured together.":
        "黑棋堵住它们共有的最后一口气，两颗白子一起被吃掉。",
    "This black stone has only 1 liberty left. That is called atari: White could capture it next move.":
        "这颗黑子只剩 1 口气。这叫“叫吃”：白棋下一步就能吃掉它。",
    "Black escapes by extending. Together the two stones have 3 liberties, so they are safe for now.":
        "黑棋长出来逃跑。两颗子合起来有 3 口气，暂时安全了。",
    "White has surrounded the empty point in the middle.":
        "白棋围住了中间的空点。",
    "Black cannot play there. The stone would have no liberties and would capture nothing. That is called suicide, and it is not allowed.":
        "黑棋不能下在那里。那颗子没有气，也吃不掉任何子。这叫“自杀”，是不允许的。",
    "The white stone at K11 is surrounded by black stones. Its only liberty is the point inside White's shape.":
        "K11 的白子被黑子包围了。它唯一的气就是白棋形状里面的那个点。",
    "Black plays inside. That stone would have no liberties, but it captures K11 first, so the move is allowed.":
        "黑棋下在里面。这颗子本来没有气，但它先吃掉了 K11，所以这步棋是允许的。",
    "This white stone has only 1 liberty.":
        "这颗白子只有 1 口气。",
    "Black captures it. But look: Black's new stone also has only 1 liberty.":
        "黑棋吃掉了它。但是看：黑棋新下的这颗子也只有 1 口气。",
    "If White could capture right back, the board would be the same as before, and the players could repeat this forever. This shape is called ko.":
        "如果白棋能马上吃回来，棋盘就和之前一模一样，双方可以永远这样重复下去。这种形状叫“劫”。",
    "Here is a ko.":
        "这是一个劫。",
    "Black captures.":
        "黑棋提子。",
    "White may not take back right away, because that would repeat the position.":
        "白棋不能马上提回来，因为那样会重复之前的局面。",
    "So White plays somewhere else first. This is called a ko threat.":
        "所以白棋先在别处下一步。这叫“劫材”。",
    "Black answers it.":
        "黑棋应了一手。",
    "Now White is allowed to take back.":
        "现在白棋可以提回来了。",
    "And now Black must wait and play somewhere else first. That is the ko rule.":
        "现在轮到黑棋要等，先在别处下一步。这就是打劫的规则。",
    "This 9×9 game is finished. Each side has built a wall.":
        "这盘 9×9 的棋下完了。双方各自筑好了墙。",
    "The small squares mark territory: empty points that only one color surrounds.":
        "小方块标出的是地盘：只被一种颜色围住的空点。",
    "Black surrounds {black_empty} empty points, and White surrounds {white_empty}. Surrounding more of the board is how you win.":
        "黑棋围住了 {black_empty} 个空点，白棋围住了 {white_empty} 个。围住更多的地方，就能赢。",
    "This black group has two separate eyes: the empty points at A19 and C19.":
        "这块黑棋有两只分开的眼：A19 和 C19 两个空点。",
    "White cannot play in an eye. The stone would have no liberties and capture nothing.":
        "白棋不能下在眼里。那颗子没有气，也吃不掉任何子。",
    "The other eye is the same. White can never fill both, so the black group can never be captured. It is alive.":
        "另一只眼也一样。白棋永远填不满两只眼，所以这块黑棋永远不会被吃。它是活棋。",
    "This white group has only one eye, at B19. Its liberties are the eye and one point outside.":
        "这块白棋只有一只眼，在 B19。它的气就是这只眼和外面的一个点。",
    "Black fills the outside liberty first.":
        "黑棋先堵住外面的气。",
    "Now the eye is White's last liberty. Black plays there and captures the whole group. One eye is not enough: the group was dead.":
        "现在这只眼是白棋最后一口气。黑棋下进去，吃掉整块白棋。一只眼不够：这块棋是死棋。",
    "In this game the walls are closed. A new stone would gain nothing.":
        "这盘棋的墙都已经封好了。再下一颗子也得不到什么。",
    "So instead of placing a stone, White passes.":
        "所以白棋不再落子，而是停一手。",
    "Black passes too.":
        "黑棋也停一手。",
    "Two passes in a row: the game is over, and the players count their points.":
        "连续两次停一手：对局结束，双方开始数子。",
    "The game is over. Now we count.":
        "对局结束了。现在我们来数一数。",
    "Black has {black_stones} stones and surrounds {black_empty} empty points: {black_stones} + {black_empty} = {black}.":
        "黑棋有 {black_stones} 颗子，围住 {black_empty} 个空点：{black_stones} + {black_empty} = {black}。",
    "White has {white_stones} stones and surrounds {white_empty} empty points: {white_stones} + {white_empty} = {white}.":
        "白棋有 {white_stones} 颗子，围住 {white_empty} 个空点：{white_stones} + {white_empty} = {white}。",
    "Without komi, Black has {black} and White has {white}.":
        "不算贴目，黑棋 {black}，白棋 {white}。",
    "Black played first, which is an advantage, so White gets {komi} extra points called komi: {white} + {komi} = {white_total}.":
        "黑棋先下有优势，所以白棋多得 {komi} 目，叫“贴目”：{white} + {komi} = {white_total}。",
    "Black still wins, by {margin} points. The half point means there can never be a tie.":
        "黑棋还是赢了，赢 {margin} 目。那半目让比赛永远不会平局。",
    # "Liberties and capturing" tutorial
    "Liberties and capturing": "气和吃子",
    "This white stone has 4 liberties, shown by the green dots. Liberties are the empty points directly next to a stone. Diagonal points don't count.":
        "这颗白子有 4 口气，就是图上的绿点。“气”是紧挨着棋子的空交叉点，斜对角的点不算。",
    "Black plays next to it. That point is no longer empty, so White has 3 liberties.":
        "黑棋下在它旁边。那个点不再是空的，所以白子只剩 3 口气。",
    "Another black stone, and only 2 liberties are left.":
        "黑棋又下一颗，只剩 2 口气了。",
    "Only 1 liberty is left. One more black stone will capture White.":
        "只剩 1 口气了。黑棋再下一颗，就能吃掉白子。",
    "Your turn! You are Black. Click the last empty point next to the white stone.":
        "轮到你了！你执黑。请点击白子旁边最后一个空点。",
    "Captured! The white stone had no liberties left, so it came off the board. Capturing opens up the board for you, and at the end of the game, whoever has surrounded more of the board wins.":
        "吃掉了！白子没有气了，所以被从棋盘上拿走。吃子能为你打开局面，而到对局结束时，围住更多地盘的一方获胜。",
    "Try again. A liberty is directly next to the stone: up, down, left, or right. The green dot shows the one that is left.":
        "再试一次。气紧挨着棋子：上、下、左、右。绿点就是剩下的那口气。",
    "This point already has a stone on it. Stones go on empty points. The green dot shows the white stone's last liberty.":
        "这个点已经有棋子了。棋子要下在空点上。绿点就是白子最后的一口气。",
    # "Atari: save your stone" tutorial
    "Atari: save your stone": "打吃：救出你的棋子",
    "This is your black stone. It has 4 liberties, shown by the green dots.":
        "这是你的黑子。它有 4 口气，就是图上的绿点。",
    "White plays next to it, so your stone has 3 liberties.":
        "白棋下在它旁边，所以你的棋子只剩 3 口气。",
    "White plays again, and only 2 liberties are left.":
        "白棋又下一颗，只剩 2 口气了。",
    "Only 1 liberty is left. A stone with one liberty is in atari: if White plays there next, your stone is captured.":
        "只剩 1 口气了。只有一口气的棋子叫“被打吃”：如果白棋下一步下在那里，你的棋子就会被吃掉。",
    "Your turn! Save your stone: click the point that gives it more liberties.":
        "轮到你了！救出你的棋子：点击能让它多出几口气的那个点。",
    "Saved! Your two stones now have 3 liberties, so White can't capture them with the next move. When your stone is in atari, add a stone on its last liberty to run away.":
        "救出来了！你的两颗棋子现在有 3 口气，白棋下一步吃不掉它们了。棋子被打吃时，在它最后一口气上再下一颗，就能逃出来。",
    "Try again. If you play there, White plays on your stone's last liberty and captures it. The green dot shows that liberty: play there yourself.":
        "再试一次。如果你下在那里，白棋就会下在你棋子最后一口气上把它吃掉。绿点就是那口气：你自己先下在那里。",
    "This point already has a stone on it. Stones go on empty points. The green dot shows your stone's last liberty.":
        "这个点已经有棋子了。棋子要下在空点上。绿点就是你棋子最后的一口气。",
    # "No suicide" tutorial
    "No suicide": "禁止自杀",
    "White's stones surround this empty point. A black stone there would have no liberties at all.":
        "白子围住了这个空点。黑棋下在那里，一口气都没有。",
    "That is called suicide, and it is not allowed: you can't play where your stone would have no liberties.":
        "这叫“自杀”，是不允许的：不能下在自己的棋子没有气的地方。",
    "In the corner it looks the same, but White's three stones have only 1 liberty left: the corner point.":
        "角上看起来一样，但白棋这三颗子只剩 1 口气了：就是角上那个点。",
    "Your turn! One of the two empty points inside White's stones is allowed. Click it.":
        "轮到你了！白子围住的两个空点里，有一个是可以下的。请点击它。",
    "Captured! Your stone had no liberties of its own, but it took White's last liberty, so White's stones came off first and yours now has room. A move that captures is never suicide.":
        "吃掉了！你的棋子本来没有气，但它紧掉了白棋最后一口气，所以白子先被提走，你的棋子也就有了气。能吃子的着法永远不是自杀。",
    "Try again. Look at the two empty points that White's stones surround. The green dot shows the one you can play.":
        "再试一次。看白子围住的那两个空点。绿点就是你可以下的那个。",
    "This point already has a stone on it. Stones go on empty points. The green dot shows the point you can play.":
        "这个点已经有棋子了。棋子要下在空点上。绿点就是你可以下的点。",
    "Not allowed: that's suicide. Your stone would have no liberties, and it captures nothing because White's stones there still have other liberties. The green dot shows the point you can play.":
        "不行：这是自杀。你的棋子没有气，而且吃不掉任何子，因为那里的白子还有别的气。绿点就是你可以下的点。",
    # "What is Go?" introduction
    "The goal of Go: surround more of the board than your opponent. Capturing stones helps you do that.":
        "围棋的目标：比对手围住更多的地盘。吃掉对方的棋子能帮你做到这一点。",
    "Go is played on a grid of lines. This is a small 9×9 board. Black plays first, then the players take turns.":
        "围棋下在纵横交错的线上。这是一块小小的 9×9 棋盘。黑棋先下，然后双方轮流落子。",
    "Each turn, a player places one stone where two lines cross. Stones never move after that.":
        "每一步，下棋的人把一颗棋子放在两条线的交叉点上。棋子放下后就不再移动。",
    "Black is building a wall on the left, and White on the right. Each wall fences in part of the board.":
        "黑棋在左边筑墙，白棋在右边筑墙。每道墙都围住了棋盘的一部分。",
    "White places a stone inside Black's area. Can it survive there?":
        "白棋在黑棋的地盘里放了一颗子。它能活下来吗？",
    "The green dots are the stone's liberties: the empty points right next to it. Black takes them away one by one.":
        "绿点是这颗棋子的“气”：紧挨着它的空交叉点。黑棋把气一口一口地堵住。",
    "Only one liberty is left. This is called atari: the stone can be captured on the next move.":
        "只剩一口气了。这叫“叫吃”：下一步这颗子就可能被吃掉。",
    "Black fills the last liberty. The white stone has no liberties, so it is captured and taken off the board.":
        "黑棋堵住了最后一口气。白子没有气了，于是被吃掉，从棋盘上拿走。",
    "The players finish closing their walls, so no gaps are left.":
        "双方把各自的墙补完整，不留缺口。",
    "Neither player can gain anything more, so White passes and Black passes. The game is over.":
        "双方都无法再多得什么，于是白棋停一手，黑棋也停一手。对局结束。",
    "Count each side's stones plus the empty points it surrounds. Black has {black}. White has {white}, "
    "plus {komi} komi for playing second, which makes {white_total}. Black wins by {margin} points!":
        "数一数双方的棋子加上各自围住的空点。黑棋 {black}。白棋 {white}，"
        "因为后下再加 {komi} 目贴目，一共 {white_total}。黑棋赢 {margin} 目！",
}


# Joseki texts keep their Chinese next to the English, in gomind/joseki.py.
ZH.update(joseki_chinese_texts())


def tr(text: str, lang: str = "en", **values) -> str:
    """Text in the chosen language, with {placeholders} filled in."""
    translated = ZH.get(text, text) if lang == "zh" else text
    return translated.format(**values) if values else translated
