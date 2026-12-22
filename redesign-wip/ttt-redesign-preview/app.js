const AGENT_IDS = ['random', 'rules', 'minimax', 'mcts', 'q_learning', 'dqn', 'imitation', 'reinforce', 'jev'];
const BOARD_SIZES = [3, 5, 9];
const SVG_NS = 'http://www.w3.org/2000/svg';
const $ = selector => document.querySelector(selector);

const TRANSLATIONS = {
  pl: {
    title: 'Kółko i krzyżyk — laboratorium AI',
    description: 'Graj i porównuj agentów kółka i krzyżyka na planszach 3×3, 5×5 i 9×9.',
    preferences: 'Preferencje',
    language: 'Język',
    darkTheme: 'Ciemny',
    lightTheme: 'Jasny',
    switchToDark: 'Przełącz na ciemny motyw',
    switchToLight: 'Przełącz na jasny motyw',
    lede: 'Graj z AI lub znajomym albo oglądaj starcia agentów.',
    game: 'Gra',
    gameMode: 'Tryb gry',
    settings: 'Ustawienia gry',
    settingsSummary: '{size}×{size}, {win} w rzędzie',
    unavailableAgents: 'Dlaczego niektórzy agenci są niedostępni?',
    humanVsAi: 'Człowiek kontra AI',
    aiVsAi: 'AI kontra AI',
    localPlayers: 'Gra lokalna',
    opponent: 'Przeciwnik',
    boardSize: 'Rozmiar planszy',
    winLength: 'Znaki do wygranej',
    xAgent: 'Agent X',
    oAgent: 'Agent O',
    games: 'Partie',
    seed: 'Ziarno',
    random: 'losowe',
    newGame: 'Nowa gra',
    runSeries: 'Uruchom serię',
    pause: 'Pauza',
    resume: 'Wznów',
    replay: 'Odtwórz ponownie',
    step: 'Krok',
    speed: 'Prędkość',
    xWins: 'Wygrane X',
    oWins: 'Wygrane O',
    draws: 'Remisy',
    ready: 'Gotowe',
    board: 'Plansza do gry w kółko i krzyżyk',
    cellEmpty: 'Wiersz {row}, kolumna {column}: puste',
    cellOccupied: 'Wiersz {row}, kolumna {column}: {mark}',
    cellWinning: 'Wiersz {row}, kolumna {column}: {mark}, zwycięska linia',
    twoPlayers: 'Dwóch graczy korzysta z tej samej planszy.',
    playsAs: '{x} gra jako X · {o} gra jako O',
    draw: 'Remis',
    playerWins: 'Gracz {player} wygrywa!',
    youWin: 'Wygrywasz!',
    aiWins: 'AI wygrywa!',
    playerTurn: 'Ruch gracza {player}',
    yourTurn: 'Twój ruch ({player})',
    aiThinking: 'AI analizuje ruch…',
    youStart: 'Zaczynasz jako X',
    aiStarts: 'AI zaczyna jako X',
    seriesMeta: '{size}×{size}, {win} w rzędzie · Ziarno {seed} · {count} {games}',
    gameCountOne: 'partia',
    gameCountMany: 'partii',
    gameProgress: 'Partia {current}/{total}',
    moveProgress: 'Partia {current}/{total} · ruch {move}',
    seriesCompleteSummary: 'Seria zakończona · X {x} : {o} O · remisy: {draws}',
    availableAgents: 'Dla tych zasad dostępni są: {agents}.',
    unavailableOnly3x3: 'Dostępny tylko dla klasycznego 3×3.',
    unavailableUnsupported: 'Ten agent nie obsługuje wybranych zasad.',
    'agent.random.name': 'Losowy',
    'agent.random.description': 'Punkt odniesienia wybierający dowolny dozwolony ruch.',
    'agent.rules.name': 'Reguły',
    'agent.rules.description': 'Ekspert taktyczny uwzględniający wygraną, blokadę, widełki, środek i narożniki.',
    'agent.minimax.name': 'Minimax',
    'agent.minimax.description': 'Optymalne przeszukiwanie z przycinaniem alfa-beta.',
    'agent.mcts.name': 'MCTS',
    'agent.mcts.description': 'Monte Carlo Tree Search wykorzystujący symulowane kontynuacje.',
    'agent.q_learning.name': 'Q-learning',
    'agent.q_learning.description': 'Czysta tabelaryczna polityka uczenia ze wzmocnieniem.',
    'agent.dqn.name': 'DQN',
    'agent.dqn.description': 'Głębokie Q-learning z neuronową funkcją wartości.',
    'agent.imitation.name': 'Imitacja',
    'agent.imitation.description': 'Polityka neuronowa uczona na optymalnych decyzjach Minimax.',
    'agent.reinforce.name': 'REINFORCE',
    'agent.reinforce.description': 'Sieć gradientu polityki trenowana z nagrodami wyznaczanymi przez solver.',
    'agent.jev.name': 'Jev (eksperymentalny)',
    'agent.jev.description': 'Eksperymentalny zdalny agent TypeSafe. W podglądzie działa lokalny tryb demonstracyjny.',
  },
  en: {
    title: 'Tic-Tac-Toe AI Lab',
    description: 'Play and compare Tic-Tac-Toe agents on 3×3, 5×5 and 9×9 boards.',
    preferences: 'Preferences',
    language: 'Language',
    darkTheme: 'Dark',
    lightTheme: 'Light',
    switchToDark: 'Switch to dark theme',
    switchToLight: 'Switch to light theme',
    lede: 'Play against a model, share the board, or watch two agents compete.',
    game: 'Game',
    gameMode: 'Game mode',
    settings: 'Game settings',
    settingsSummary: '{size}×{size}, {win} in a row',
    unavailableAgents: 'Why are some agents unavailable?',
    humanVsAi: 'Human vs AI',
    aiVsAi: 'AI vs AI',
    localPlayers: 'Local players',
    opponent: 'Opponent',
    boardSize: 'Board size',
    winLength: 'Marks to win',
    xAgent: 'X agent',
    oAgent: 'O agent',
    games: 'Games',
    seed: 'Seed',
    random: 'random',
    newGame: 'New game',
    runSeries: 'Run series',
    pause: 'Pause',
    resume: 'Resume',
    replay: 'Replay',
    step: 'Step',
    speed: 'Speed',
    xWins: 'X wins',
    oWins: 'O wins',
    draws: 'Draws',
    ready: 'Ready',
    board: 'Tic-Tac-Toe board',
    cellEmpty: 'Row {row}, column {column}: empty',
    cellOccupied: 'Row {row}, column {column}: {mark}',
    cellWinning: 'Row {row}, column {column}: {mark}, winning line',
    twoPlayers: 'Two players share this board.',
    playsAs: '{x} plays X · {o} plays O',
    draw: 'Draw',
    playerWins: 'Player {player} wins!',
    youWin: 'You win!',
    aiWins: 'AI wins!',
    playerTurn: "Player {player}'s turn",
    yourTurn: 'Your turn ({player})',
    aiThinking: 'AI is thinking…',
    youStart: 'You start as X',
    aiStarts: 'AI starts as X',
    seriesMeta: '{size}×{size}, {win} in a row · Seed {seed} · {count} {games}',
    gameCountOne: 'game',
    gameCountMany: 'games',
    gameProgress: 'Game {current}/{total}',
    moveProgress: 'Game {current}/{total} · move {move}',
    seriesCompleteSummary: 'Series complete · X {x} : {o} O · {draws} draws',
    availableAgents: 'Available for these rules: {agents}.',
    unavailableOnly3x3: 'Available only for classic 3×3.',
    unavailableUnsupported: 'This agent does not support the selected rules.',
    'agent.random.name': 'Random',
    'agent.random.description': 'Baseline picking any legal move.',
    'agent.rules.name': 'Rules',
    'agent.rules.description': 'Tactical heuristic checking wins, blocks, forks, center, and corners.',
    'agent.minimax.name': 'Minimax',
    'agent.minimax.description': 'Optimal search with alpha-beta pruning.',
    'agent.mcts.name': 'MCTS',
    'agent.mcts.description': 'Monte Carlo Tree Search using simulated playouts.',
    'agent.q_learning.name': 'Q-learning',
    'agent.q_learning.description': 'Pure tabular reinforcement-learning policy.',
    'agent.dqn.name': 'DQN',
    'agent.dqn.description': 'Deep Q-network value policy.',
    'agent.imitation.name': 'Imitation',
    'agent.imitation.description': 'Neural policy trained on optimal Minimax choices.',
    'agent.reinforce.name': 'REINFORCE',
    'agent.reinforce.description': 'Policy-gradient neural network trained with solver rewards.',
    'agent.jev.name': 'Jev (experimental)',
    'agent.jev.description': 'Experimental remote agent by TypeSafe. Runs locally in this UI preview.',
  },
};

/* ---------------- 50 Human Hand-Drawn X & 50 O Archetypes ---------------- */

function clampCoord(val, min = 13, max = 87) {
  return Math.max(min, Math.min(max, val));
}

function buildOrganicXPaths(p) {
  const { w, h, cx, cy, slant, d1a, d1b, d2a, d2b, bow1, bow2, s1, s2, rev } = p;
  const makeStroke = (xStart, yStart, xEnd, yEnd, bow, sWave) => {
    const dx = xEnd - xStart;
    const dy = yEnd - yStart;
    const len = Math.hypot(dx, dy) || 1;
    const px = -dy / len;
    const py = dx / len;
    const midX = 50 + cx;
    const midY = 50 + cy;
    const baseMidX = (xStart + xEnd) / 2;
    const baseMidY = (yStart + yEnd) / 2;
    const crossShiftX = (midX - baseMidX) * 0.65;
    const crossShiftY = (midY - baseMidY) * 0.65;

    const c1x = clampCoord(xStart + dx * 0.33 + crossShiftX + px * (bow + sWave));
    const c1y = clampCoord(yStart + dy * 0.33 + crossShiftY + py * (bow + sWave));
    const c2x = clampCoord(xStart + dx * 0.67 + crossShiftX + px * (bow - sWave));
    const c2y = clampCoord(yStart + dy * 0.67 + crossShiftY + py * (bow - sWave));
    return `M ${clampCoord(xStart).toFixed(1)} ${clampCoord(yStart).toFixed(1)} C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${clampCoord(xEnd).toFixed(1)} ${clampCoord(yEnd).toFixed(1)}`;
  };

  const d1 = makeStroke(50 - w + slant - d1a, 50 - h - d1a, 50 + w - slant + d1b, 50 + h + d1b, bow1, s1);
  const d2 = makeStroke(50 + w + slant + d2a, 50 - h - d2a, 50 - w - slant - d2b, 50 + h + d2b, bow2, s2);
  return rev ? [d2, d1] : [d1, d2];
}

const X_PRESETS = [
  // 1-10: Balanced, tall, wide, crossing shifts
  { w: 29, h: 30, cx: 0, cy: 0, slant: 0, d1a: 0, d1b: 1, d2a: 0, d2b: 0, bow1: 1.4, bow2: -1.2, s1: 0, s2: 0, rev: false },
  { w: 23, h: 33, cx: 0, cy: -1, slant: 1, d1a: 1, d1b: 1, d2a: 0, d2b: 1, bow1: -1.2, bow2: 1.5, s1: 0, s2: 0, rev: false },
  { w: 33, h: 25, cx: 1, cy: 0, slant: -1, d1a: 0, d1b: 1, d2a: 1, d2b: 0, bow1: 1.8, bow2: 1.1, s1: 0, s2: 0, rev: false },
  { w: 28, h: 32, cx: 0, cy: -5, slant: 0, d1a: 0, d1b: 2, d2a: 0, d2b: 2, bow1: -1.5, bow2: 1.6, s1: 0.6, s2: -0.5, rev: false },
  { w: 29, h: 32, cx: 0, cy: 5, slant: 0, d1a: 2, d1b: 0, d2a: 2, d2b: 0, bow1: 1.7, bow2: -1.6, s1: -0.5, s2: 0.6, rev: false },
  { w: 30, h: 30, cx: -5, cy: 0, slant: 0, d1a: 1, d1b: 1, d2a: -1, d2b: 2, bow1: 1.5, bow2: 1.8, s1: 0, s2: 0, rev: false },
  { w: 30, h: 30, cx: 5, cy: 0, slant: 0, d1a: -1, d1b: 2, d2a: 2, d2b: -1, bow1: -1.6, bow2: -1.4, s1: 0, s2: 0, rev: false },
  { w: 28, h: 31, cx: 0, cy: 0, slant: 0, d1a: 1, d1b: 1, d2a: 1, d2b: 1, bow1: -3.6, bow2: 3.6, s1: 0, s2: 0, rev: false },
  { w: 28, h: 31, cx: 0, cy: 0, slant: 0, d1a: 0, d1b: 0, d2a: 0, d2b: 0, bow1: 3.4, bow2: -3.4, s1: 0, s2: 0, rev: false },
  { w: 27, h: 30, cx: 1, cy: -1, slant: 4.5, d1a: 1, d1b: 0, d2a: 2, d2b: 1, bow1: 1.2, bow2: -1.8, s1: 0, s2: 0, rev: false },

  // 11-20: Back-slant, asymmetric overshoots, reverse stroke order
  { w: 27, h: 30, cx: -1, cy: 1, slant: -4.5, d1a: 0, d1b: 1, d2a: 1, d2b: 2, bow1: -1.4, bow2: 1.6, s1: 0, s2: 0, rev: false },
  { w: 28, h: 29, cx: 1, cy: 1, slant: 1, d1a: -2, d1b: 5, d2a: -2, d2b: -2, bow1: 1.3, bow2: -1.1, s1: 0.7, s2: 0, rev: false },
  { w: 28, h: 29, cx: -1, cy: 1, slant: -1, d1a: -2, d1b: -2, d2a: 0, d2b: 5, bow1: -1.0, bow2: 1.7, s1: 0, s2: -0.7, rev: true },
  { w: 28, h: 30, cx: 0, cy: -2, slant: 0, d1a: 5, d1b: -1, d2a: -1, d2b: 1, bow1: 2.0, bow2: -1.3, s1: 0, s2: 0, rev: false },
  { w: 28, h: 30, cx: 0, cy: -2, slant: 0, d1a: -1, d1b: 1, d2a: 5, d2b: -1, bow1: -1.2, bow2: 2.1, s1: 0, s2: 0, rev: true },
  { w: 25, h: 26, cx: 0, cy: 0, slant: 1.5, d1a: 0, d1b: 1, d2a: 0, d2b: 0, bow1: 0.9, bow2: -0.8, s1: 0.4, s2: -0.4, rev: false },
  { w: 33, h: 33, cx: -1, cy: 1, slant: -1.5, d1a: 1, d1b: 1, d2a: 1, d2b: 1, bow1: 2.1, bow2: -2.0, s1: -0.6, s2: 0.6, rev: false },
  { w: 29, h: 31, cx: 2, cy: -2, slant: 2, d1a: 2, d1b: 0, d2a: 0, d2b: 3, bow1: 0.6, bow2: 1.4, s1: 2.2, s2: -0.8, rev: false },
  { w: 29, h: 31, cx: -2, cy: 2, slant: -2, d1a: 0, d1b: 3, d2a: 2, d2b: 0, bow1: -1.3, bow2: -0.7, s1: -0.8, s2: 2.2, rev: true },
  { w: 30, h: 29, cx: 0, cy: 0, slant: 3, d1a: 3, d1b: -2, d2a: -2, d2b: 3, bow1: 2.5, bow2: 2.3, s1: 0, s2: 0, rev: false },

  // 21-30: Gentle S-waves, pinched/open diagonals, tall/wide leans
  { w: 24, h: 32, cx: 2, cy: -3, slant: 3.5, d1a: 0, d1b: 2, d2a: 1, d2b: -1, bow1: -1.8, bow2: 1.2, s1: 1.5, s2: 0.5, rev: false },
  { w: 24, h: 32, cx: -2, cy: 3, slant: -3.5, d1a: 1, d1b: -1, d2a: 0, d2b: 2, bow1: 1.4, bow2: -1.9, s1: -0.5, s2: -1.5, rev: false },
  { w: 32, h: 26, cx: 0, cy: -3, slant: 2, d1a: 1, d1b: 2, d2a: 1, d2b: 2, bow1: -2.4, bow2: 2.2, s1: 0.8, s2: -0.8, rev: false },
  { w: 32, h: 26, cx: 0, cy: 3, slant: -2, d1a: 2, d1b: 1, d2a: 2, d2b: 1, bow1: 2.4, bow2: -2.2, s1: -0.8, s2: 0.8, rev: true },
  { w: 28, h: 30, cx: -4, cy: -4, slant: 1, d1a: -1, d1b: 3, d2a: -1, d2b: 2, bow1: 1.6, bow2: -1.4, s1: 0, s2: 1.1, rev: false },
  { w: 28, h: 30, cx: 4, cy: 4, slant: -1, d1a: 3, d1b: -1, d2a: 2, d2b: -1, bow1: -1.6, bow2: 1.4, s1: 1.1, s2: 0, rev: false },
  { w: 28, h: 30, cx: 4, cy: -4, slant: 0, d1a: 2, d1b: 0, d2a: -1, d2b: 3, bow1: 2.0, bow2: 1.7, s1: -0.9, s2: 0, rev: false },
  { w: 28, h: 30, cx: -4, cy: 4, slant: 0, d1a: 0, d1b: 2, d2a: 3, d2b: -1, bow1: -2.0, bow2: -1.7, s1: 0, s2: -0.9, rev: true },
  { w: 26, h: 28, cx: 1, cy: 0, slant: 5, d1a: 2, d1b: 1, d2a: 0, d2b: 2, bow1: 1.1, bow2: -1.5, s1: 1.2, s2: -1.2, rev: false },
  { w: 26, h: 28, cx: -1, cy: 0, slant: -5, d1a: 1, d1b: 2, d2a: 2, d2b: 0, bow1: -1.1, bow2: 1.5, s1: -1.2, s2: 1.2, rev: false },

  // 31-40: Crisp fast-pen asymmetric X variations
  { w: 31, h: 29, cx: 2, cy: 1, slant: 0.5, d1a: 3, d1b: 1, d2a: -2, d2b: 1, bow1: 3.1, bow2: -0.9, s1: 0, s2: 1.4, rev: false },
  { w: 31, h: 29, cx: -2, cy: -1, slant: -0.5, d1a: 1, d1b: 3, d2a: 1, d2b: -2, bow1: -0.9, bow2: 3.1, s1: 1.4, s2: 0, rev: false },
  { w: 27, h: 32, cx: 0, cy: 2, slant: 2.5, d1a: 2, d1b: -1, d2a: 3, d2b: 0, bow1: -2.7, bow2: -1.8, s1: 0.7, s2: 0.7, rev: false },
  { w: 27, h: 32, cx: 0, cy: -2, slant: -2.5, d1a: -1, d1b: 2, d2a: 0, d2b: 3, bow1: 2.7, bow2: 1.8, s1: -0.7, s2: -0.7, rev: true },
  { w: 30, h: 27, cx: 3, cy: 0, slant: 1.5, d1a: -1, d1b: 4, d2a: 2, d2b: -1, bow1: 1.5, bow2: -2.8, s1: 1.8, s2: 0, rev: false },
  { w: 30, h: 27, cx: -3, cy: 0, slant: -1.5, d1a: 4, d1b: -1, d2a: -1, d2b: 2, bow1: -2.8, bow2: 1.5, s1: 0, s2: 1.8, rev: false },
  { w: 25, h: 29, cx: 1, cy: -3, slant: 3, d1a: 1, d1b: 3, d2a: 1, d2b: 1, bow1: 2.2, bow2: 0.8, s1: -1.3, s2: 1.1, rev: false },
  { w: 25, h: 29, cx: -1, cy: 3, slant: -3, d1a: 3, d1b: 1, d2a: 1, d2b: 1, bow1: 0.8, bow2: 2.2, s1: 1.1, s2: -1.3, rev: true },
  { w: 32, h: 31, cx: 0, cy: 1, slant: 1, d1a: -2, d1b: 2, d2a: 2, d2b: -2, bow1: -3.2, bow2: 2.6, s1: 0.5, s2: -0.5, rev: false },
  { w: 32, h: 31, cx: 0, cy: -1, slant: -1, d1a: 2, d1b: -2, d2a: -2, d2b: 2, bow1: 2.6, bow2: -3.2, s1: -0.5, s2: 0.5, rev: false },

  // 41-50: Compact, wide-arc, slightly bowed, unequal-arm doodles
  { w: 24, h: 25, cx: 1, cy: 1, slant: 2, d1a: 1, d1b: 2, d2a: 2, d2b: 1, bow1: 1.7, bow2: -1.5, s1: 0, s2: 0, rev: false },
  { w: 24, h: 25, cx: -1, cy: -1, slant: -2, d1a: 2, d1b: 1, d2a: 1, d2b: 2, bow1: -1.7, bow2: 1.5, s1: 0, s2: 0, rev: true },
  { w: 29, h: 33, cx: 3, cy: 2, slant: 0, d1a: 0, d1b: 3, d2a: 1, d2b: 0, bow1: 3.8, bow2: -1.2, s1: -1.0, s2: 0.8, rev: false },
  { w: 29, h: 33, cx: -3, cy: -2, slant: 0, d1a: 3, d1b: 0, d2a: 0, d2b: 1, bow1: -1.2, bow2: 3.8, s1: 0.8, s2: -1.0, rev: false },
  { w: 31, h: 28, cx: -2, cy: 2, slant: 4, d1a: 1, d1b: 0, d2a: 3, d2b: 2, bow1: -2.1, bow2: 2.4, s1: 1.6, s2: -0.6, rev: false },
  { w: 31, h: 28, cx: 2, cy: -2, slant: -4, d1a: 0, d1b: 1, d2a: 2, d2b: 3, bow1: 2.4, bow2: -2.1, s1: -0.6, s2: 1.6, rev: true },
  { w: 27, h: 27, cx: 0, cy: 4, slant: 2.5, d1a: 4, d1b: -1, d2a: 4, d2b: -1, bow1: -1.4, bow2: 1.4, s1: 1.9, s2: -1.9, rev: false },
  { w: 27, h: 27, cx: 0, cy: -4, slant: -2.5, d1a: -1, d1b: 4, d2a: -1, d2b: 4, bow1: 1.4, bow2: -1.4, s1: -1.9, s2: 1.9, rev: false },
  { w: 30, h: 31, cx: 2, cy: 0, slant: -2, d1a: 2, d1b: 3, d2a: -1, d2b: 1, bow1: 2.9, bow2: 1.9, s1: 0.9, s2: -1.4, rev: false },
  { w: 30, h: 31, cx: -2, cy: 0, slant: 2, d1a: -1, d1b: 1, d2a: 2, d2b: 3, bow1: -1.9, bow2: -2.9, s1: -1.4, s2: 0.9, rev: false },
];

function sampleOrganicO(p, t) {
  const startRad = (p.start * Math.PI) / 180;
  const sweepRad = (p.sweep * Math.PI) / 180;
  const tiltRad = (p.tilt * Math.PI) / 180;
  const flatRad = (p.flatA * Math.PI) / 180;
  const angle = startRad + p.dir * t * sweepRad;
  const ca = Math.cos(angle);
  const sa = Math.sin(angle);

  // Smooth low-frequency human distortions (no sharp corners or perpendicular stems)
  const eggScale = 1 - p.egg * sa;
  const sqScale = 1 + p.sq * Math.cos(4 * angle);
  const flatAlign = Math.max(0, Math.cos(angle - flatRad));
  const flatScale = 1 - p.flat * flatAlign * flatAlign;

  // Smooth tangential radial drift only along the final 28% of the loop
  const u = Math.max(0, Math.min(1, (t - 0.72) / 0.28));
  const drift = p.drift * u * u * (3 - 2 * u);

  const lx = p.rx * eggScale * sqScale * flatScale * ca + drift * ca;
  const ly = p.ry * sqScale * flatScale * sa + drift * sa;

  const ct = Math.cos(tiltRad);
  const st = Math.sin(tiltRad);
  return {
    x: clampCoord(50 + lx * ct - ly * st, 12, 88),
    y: clampCoord(50 + lx * st + ly * ct, 12, 88),
  };
}

function buildOrganicOPath(p) {
  const N = 14;
  const pts = [];
  for (let i = 0; i < N; i++) {
    pts.push(sampleOrganicO(p, i / (N - 1)));
  }
  const pre = sampleOrganicO(p, -1 / (N - 1));
  const post = sampleOrganicO(p, 1 + 1 / (N - 1));

  const segs = [`M ${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`];
  for (let i = 0; i < N - 1; i++) {
    const p0 = i === 0 ? pre : pts[i - 1];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = i === N - 2 ? post : pts[i + 2];
    const c1x = clampCoord(p1.x + (p2.x - p0.x) / 6, 10, 90);
    const c1y = clampCoord(p1.y + (p2.y - p0.y) / 6, 10, 90);
    const c2x = clampCoord(p2.x - (p3.x - p1.x) / 6, 10, 90);
    const c2y = clampCoord(p2.y - (p3.y - p1.y) / 6, 10, 90);
    segs.push(`C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`);
  }
  return segs.join(' ');
}

const O_PRESETS = [
  // 1-10: Classic counter-clockwise loops with gentle gaps, clean joins, or smooth tangential spiral overlaps
  { rx: 30, ry: 31, tilt: -6, start: -62, sweep: 374, dir: -1, drift: -1.8, egg: 0.03, sq: 0.01, flat: 0.02, flatA: 180 },
  { rx: 31, ry: 30, tilt: 8, start: -52, sweep: 344, dir: -1, drift: 0.4, egg: -0.02, sq: 0.02, flat: 0.03, flatA: 90 },
  { rx: 28, ry: 32, tilt: 16, start: -70, sweep: 368, dir: -1, drift: -1.2, egg: 0.04, sq: 0.00, flat: 0.02, flatA: 210 },
  { rx: 32, ry: 28, tilt: -18, start: -80, sweep: 378, dir: -1, drift: -2.2, egg: -0.03, sq: 0.02, flat: 0.03, flatA: 0 },
  { rx: 25, ry: 33, tilt: 6, start: -85, sweep: 364, dir: -1, drift: -0.8, egg: 0.05, sq: -0.02, flat: 0.04, flatA: 170 },
  { rx: 34, ry: 26, tilt: -8, start: -50, sweep: 372, dir: -1, drift: -1.6, egg: 0.00, sq: 0.03, flat: 0.04, flatA: 90 },
  { rx: 30, ry: 30, tilt: 4, start: -68, sweep: 362, dir: -1, drift: -0.6, egg: 0.01, sq: 0.055, flat: 0.02, flatA: 45 },
  { rx: 29, ry: 32, tilt: -10, start: -90, sweep: 382, dir: -1, drift: -2.8, egg: 0.07, sq: -0.01, flat: 0.03, flatA: 140 },
  { rx: 31, ry: 29, tilt: 12, start: -55, sweep: 386, dir: -1, drift: -3.1, egg: -0.04, sq: 0.02, flat: 0.02, flatA: 270 },
  { rx: 30, ry: 31, tilt: -4, start: -42, sweep: 342, dir: -1, drift: 0.8, egg: 0.02, sq: 0.03, flat: 0.05, flatA: 185 },

  // 11-20: Clockwise (left-handed curve feel) + varied start angles
  { rx: 30, ry: 31, tilt: 7, start: -115, sweep: 372, dir: 1, drift: -1.7, egg: 0.03, sq: 0.01, flat: 0.03, flatA: 20 },
  { rx: 31, ry: 29, tilt: -12, start: -125, sweep: 346, dir: 1, drift: 0.5, egg: -0.03, sq: 0.02, flat: 0.04, flatA: 95 },
  { rx: 27, ry: 33, tilt: -8, start: -105, sweep: 380, dir: 1, drift: -2.4, egg: 0.06, sq: 0.00, flat: 0.02, flatA: 340 },
  { rx: 33, ry: 27, tilt: 14, start: -135, sweep: 366, dir: 1, drift: -1.1, egg: -0.04, sq: 0.04, flat: 0.03, flatA: 85 },
  { rx: 29, ry: 30, tilt: 3, start: -110, sweep: 385, dir: 1, drift: -3.0, egg: 0.02, sq: 0.05, flat: 0.02, flatA: 200 },
  { rx: 26, ry: 27, tilt: -15, start: -65, sweep: 368, dir: -1, drift: -1.3, egg: 0.04, sq: 0.02, flat: 0.03, flatA: 160 },
  { rx: 34, ry: 33, tilt: 10, start: -75, sweep: 376, dir: -1, drift: -2.0, egg: -0.02, sq: 0.01, flat: 0.02, flatA: 70 },
  { rx: 29, ry: 31, tilt: -22, start: -58, sweep: 350, dir: -1, drift: 0.6, egg: 0.05, sq: -0.02, flat: 0.05, flatA: 195 },
  { rx: 31, ry: 28, tilt: 24, start: -72, sweep: 374, dir: -1, drift: -1.9, egg: -0.06, sq: 0.03, flat: 0.04, flatA: 80 },
  { rx: 30, ry: 32, tilt: 0, start: -90, sweep: 346, dir: -1, drift: 0.3, egg: 0.07, sq: 0.01, flat: 0.03, flatA: 90 },

  // 21-30: Egg-shaped, pear-shaped, flat-dragged, squircle doodles
  { rx: 28, ry: 32, tilt: -5, start: -48, sweep: 378, dir: -1, drift: -2.3, egg: 0.08, sq: 0.00, flat: 0.05, flatA: 175 },
  { rx: 29, ry: 32, tilt: 9, start: -60, sweep: 370, dir: -1, drift: -1.5, egg: -0.08, sq: 0.02, flat: 0.04, flatA: 5 },
  { rx: 31, ry: 31, tilt: -14, start: -82, sweep: 360, dir: -1, drift: -0.5, egg: 0.02, sq: 0.06, flat: 0.06, flatA: 92 },
  { rx: 30, ry: 30, tilt: 18, start: -66, sweep: 384, dir: -1, drift: -2.7, egg: -0.03, sq: -0.04, flat: 0.05, flatA: 182 },
  { rx: 27, ry: 33, tilt: 12, start: -102, sweep: 348, dir: 1, drift: 0.7, egg: 0.05, sq: 0.03, flat: 0.06, flatA: 268 },
  { rx: 33, ry: 28, tilt: -16, start: -120, sweep: 376, dir: 1, drift: -2.1, egg: -0.05, sq: 0.02, flat: 0.05, flatA: 88 },
  { rx: 26, ry: 29, tilt: 20, start: -54, sweep: 382, dir: -1, drift: -2.5, egg: 0.04, sq: 0.04, flat: 0.02, flatA: 130 },
  { rx: 32, ry: 30, tilt: -20, start: -78, sweep: 340, dir: -1, drift: 0.2, egg: -0.02, sq: 0.05, flat: 0.04, flatA: 310 },
  { rx: 28, ry: 31, tilt: 5, start: -35, sweep: 370, dir: -1, drift: -1.4, egg: 0.06, sq: -0.03, flat: 0.06, flatA: 190 },
  { rx: 31, ry: 29, tilt: -7, start: -145, sweep: 374, dir: 1, drift: -1.8, egg: -0.06, sq: 0.03, flat: 0.05, flatA: 15 },

  // 31-40: Subtle wider/tighter aspect ratios + gentle inward spiral finishes
  { rx: 25, ry: 31, tilt: -11, start: -64, sweep: 386, dir: -1, drift: -2.9, egg: 0.03, sq: 0.02, flat: 0.03, flatA: 100 },
  { rx: 33, ry: 26, tilt: 11, start: -74, sweep: 380, dir: -1, drift: -2.2, egg: -0.04, sq: 0.01, flat: 0.04, flatA: 260 },
  { rx: 29, ry: 29, tilt: -25, start: -50, sweep: 365, dir: -1, drift: -0.9, egg: 0.00, sq: 0.045, flat: 0.05, flatA: 40 },
  { rx: 29, ry: 29, tilt: 25, start: -128, sweep: 365, dir: 1, drift: -0.9, egg: 0.00, sq: 0.045, flat: 0.05, flatA: 140 },
  { rx: 27, ry: 30, tilt: 4, start: -88, sweep: 344, dir: -1, drift: 1.1, egg: 0.07, sq: -0.01, flat: 0.03, flatA: 220 },
  { rx: 30, ry: 27, tilt: -4, start: -94, sweep: 348, dir: 1, drift: 1.0, egg: -0.07, sq: 0.02, flat: 0.03, flatA: 320 },
  { rx: 32, ry: 32, tilt: 15, start: -40, sweep: 376, dir: -1, drift: -2.0, egg: 0.03, sq: -0.03, flat: 0.06, flatA: 175 },
  { rx: 26, ry: 26, tilt: -15, start: -112, sweep: 378, dir: 1, drift: -1.9, egg: -0.03, sq: 0.04, flat: 0.04, flatA: 85 },
  { rx: 28, ry: 33, tilt: 19, start: -62, sweep: 352, dir: -1, drift: 0.4, egg: 0.05, sq: 0.02, flat: 0.05, flatA: 120 },
  { rx: 33, ry: 28, tilt: -19, start: -118, sweep: 352, dir: 1, drift: 0.4, egg: -0.05, sq: 0.02, flat: 0.05, flatA: 240 },

  // 41-50: Remaining distinct organic combinations
  { rx: 30, ry: 32, tilt: -9, start: -70, sweep: 388, dir: -1, drift: -3.2, egg: 0.04, sq: 0.03, flat: 0.02, flatA: 90 },
  { rx: 31, ry: 28, tilt: 13, start: -56, sweep: 372, dir: -1, drift: -1.5, egg: -0.06, sq: 0.05, flat: 0.04, flatA: 180 },
  { rx: 27, ry: 31, tilt: -17, start: -108, sweep: 384, dir: 1, drift: -2.6, egg: 0.06, sq: -0.02, flat: 0.03, flatA: 10 },
  { rx: 32, ry: 29, tilt: 6, start: -46, sweep: 340, dir: -1, drift: 0.9, egg: 0.01, sq: 0.04, flat: 0.06, flatA: 270 },
  { rx: 28, ry: 28, tilt: -10, start: -82, sweep: 374, dir: -1, drift: -1.6, egg: -0.04, sq: -0.04, flat: 0.05, flatA: 150 },
  { rx: 31, ry: 33, tilt: 14, start: -68, sweep: 366, dir: -1, drift: -1.0, egg: 0.07, sq: 0.01, flat: 0.04, flatA: 30 },
  { rx: 33, ry: 30, tilt: -12, start: -130, sweep: 374, dir: 1, drift: -1.7, egg: -0.04, sq: 0.03, flat: 0.05, flatA: 200 },
  { rx: 26, ry: 32, tilt: 8, start: -52, sweep: 382, dir: -1, drift: -2.4, egg: 0.02, sq: 0.055, flat: 0.02, flatA: 75 },
  { rx: 32, ry: 27, tilt: -21, start: -76, sweep: 348, dir: -1, drift: 0.5, egg: -0.05, sq: 0.02, flat: 0.06, flatA: 185 },
  { rx: 29, ry: 31, tilt: 22, start: -96, sweep: 378, dir: -1, drift: -2.1, egg: 0.05, sq: -0.02, flat: 0.04, flatA: 255 },
];

const X_ARCHETYPES = X_PRESETS.map(buildOrganicXPaths);
const O_ARCHETYPES = O_PRESETS.map(buildOrganicOPath);

const boardElement = $('#board');
const boardStageElement = $('#board-stage');
const boardInkLayerElement = $('#board-ink-layer');
const playPanelElement = $('#play-panel');
const boardGridElement = $('#board-grid-svg');
const boardStrikeElement = $('#board-strike-svg');
const eraseMaskPathElement = $('#erase-mask-path');
const eraserGuidePathElement = $('#eraser-guide-path');
const drawEmblemElement = $('#draw-emblem');
const drawStampElement = $('#draw-stamp');
const drawStampTextElement = $('#draw-stamp-text');
const drawArrowElement = $('#draw-arrow');
const statusElement = $('#status');
const noteElement = $('#algorithm-note');

let language = 'pl';
let theme = 'light';
let mode = 'human';
let activeRules = {boardSize: 3, winLength: 3};
let board = [];
let cellStates = [];
let renderedBoardSize = 0;
let currentPlayer = 1;
let humanPlayer = -1;
let busy = false;
let finished = false;
let winningLine = null;
let replay = null;
let replayTimer = null;
let aiTimeout = null;
let statusState = {key: 'yourTurn', params: {player: 'O'}};
let rovingCellIndex = 0;

// Winning strike-through & draw / transition state
let strikeKey = null;
let strikeDrawTimeout = null;
let demoWinPattern = 0;
let winStyle = 'halo-angle-long';
let drawStyle = 'status-badge';
let erasePattern = 'diag-zigzag';
let eraserDurationMs = 1500;
let isDrawResult = false;
let drawKey = null;
let boardTransitionId = 0;
let eraseRafId = null;
let gridDrawTimeout = null;
let initMarksTimeout = null;
let handoffTimeout = null;
let gridTransitionActive = false;
let markAnimInFlight = false;
let strikeInFlight = false;
let pendingMove = null;
let hoveredCellButton = null;

// Unified Physical Tool Stage Choreographer (#tool-stage)
const toolStageEl = $('#tool-stage');
const deskPropsEl = $('.desk-props');
const sheetElement = $('.notebook-sheet');
const spreadLeftEl = $('#spread-left');
const spreadRightEl = $('#spread-right');
const scene3dCanvasEl = $('#scene3d-canvas');
const scene3dBgEl = $('#scene3d-bg');
const scene3dNoticesEl = $('#scene3d-notices');
const scene3dClockEl = $('#scene3d-clock');
const scene3dWindowWorldEl = $('#scene3d-window-world');
const alpineVideoEl = $('#alpine-video');
const alpineMaskStrokesEl = $('#alpine-mask-strokes');
const alpineCondensationMaskEl = $('#alpine-condensation-mask');
const alpineCondensationBaseEl = $('#alpine-condensation-base');
const alpineBreathGroupEl = $('#alpine-breath-group');
const alpineSnowEl = $('#alpine-snow');
const alpineMugSteamEl = $('#alpine-mug-steam');
const scene3dRestToolsEl = $('#scene3d-rest-tools');
let alpineSnowReady = false;
let alpineBreathTimeout = null;
let alpineBreathEndTimeout = null;
let alpineMaskRafId = null;
const alpineReducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)');
document.addEventListener('visibilitychange', () => {
  if (!alpineVideoEl || !alpineVideoEl.getAttribute('src')) return;
  if (document.hidden || alpineReducedMotion?.matches || scene3dActive?.id !== 'alpine') {
    alpineVideoEl.pause();
  } else {
    alpineVideoEl.play().catch(() => {});
  }
});
const finePointerQuery = window.matchMedia?.('(pointer: fine)');

/* ---------------- 3D Blender Scene Projection & Resting Tool Engine ---------------- */

const scene3dMetaCache = new Map();
const scene3dMetaPending = new Map();
const scene3dPreloaded = new Map();
let scene3dActive = null;
let scene3dBgSwapToken = 0;
let sceneStyle = 'gouache';
let scene3dClockTimer = null;
let scene3dClockLastSec = null;
let scene3dClockLastSecDeg = null;
let scene3dClockKey = '';

function stopScene3dClock() {
  if (scene3dClockTimer !== null) {
    clearInterval(scene3dClockTimer);
    scene3dClockTimer = null;
  }
  scene3dClockLastSec = null;
  scene3dClockLastSecDeg = null;
  scene3dClockKey = '';
  if (scene3dClockEl) scene3dClockEl.replaceChildren();
}

function updateScene3dClockHands() {
  if (!scene3dClockEl || !scene3dClockEl.firstChild) return;
  const now = new Date();
  const s = now.getUTCSeconds();
  if (s === scene3dClockLastSec) return;
  scene3dClockLastSec = s;
  const m = now.getUTCMinutes();
  const h = now.getUTCHours() % 12;

  const hrDeg = (h + m / 60 + s / 3600) * 30;
  const minDeg = (m + s / 60) * 6;
  const targetSecDeg = s * 6;
  if (scene3dClockLastSecDeg === null) {
    scene3dClockLastSecDeg = targetSecDeg;
  } else {
    const mod = ((scene3dClockLastSecDeg % 360) + 360) % 360;
    let delta = targetSecDeg - mod;
    if (delta < 0) delta += 360;
    scene3dClockLastSecDeg += delta;
  }

  const hrEl = scene3dClockEl.querySelector('#clock-hand-hour');
  const minEl = scene3dClockEl.querySelector('#clock-hand-minute');
  const secEl = scene3dClockEl.querySelector('#clock-hand-second');
  if (hrEl) hrEl.setAttribute('transform', `rotate(${hrDeg.toFixed(2)} 100 100)`);
  if (minEl) minEl.setAttribute('transform', `rotate(${minDeg.toFixed(2)} 100 100)`);
  if (secEl) secEl.style.transform = `rotate(${scene3dClockLastSecDeg.toFixed(1)}deg)`;
}

function syncScene3dClock(meta) {
  if (!scene3dClockEl || !meta?.clock) {
    stopScene3dClock();
    return;
  }
  const { centerU, centerV, rxPx, ryPx } = meta.clock;
  const cx = centerU * meta.width;
  const cy = centerV * meta.height;
  scene3dClockEl.style.left = `${(cx - rxPx).toFixed(2)}px`;
  scene3dClockEl.style.top = `${(cy - ryPx).toFixed(2)}px`;
  scene3dClockEl.style.width = `${(rxPx * 2).toFixed(2)}px`;
  scene3dClockEl.style.height = `${(ryPx * 2).toFixed(2)}px`;

  const key = `${meta.id}:${centerU}:${centerV}:${rxPx}:${ryPx}`;
  if (scene3dClockKey !== key) {
    scene3dClockKey = key;
    scene3dClockLastSec = null;
    scene3dClockLastSecDeg = null;
    scene3dClockEl.innerHTML = `
      <svg viewBox="0 0 200 200" aria-hidden="true" focusable="false">
        <defs>
          <filter id="clock-hand-shadow" x="-30%" y="-30%" width="160%" height="160%">
            <feDropShadow dx="1.5" dy="2.2" stdDeviation="1.6" flood-color="#0b1014" flood-opacity="0.34" />
          </filter>
        </defs>
        <g filter="url(#clock-hand-shadow)">
          <g id="clock-hand-hour" transform="rotate(0 100 100)">
            <path d="M 96.2 106 L 97.6 56 L 100 50 L 102.4 56 L 103.8 106 Z" fill="#1b2024" />
          </g>
          <g id="clock-hand-minute" transform="rotate(0 100 100)">
            <path d="M 97.2 110 L 98.3 32 L 100 25 L 101.7 32 L 102.8 110 Z" fill="#1f252a" />
          </g>
          <g id="clock-hand-second" class="clock-hand-sec" style="transform-origin: 100px 100px;">
            <line x1="100" y1="122" x2="100" y2="21" stroke="#b93228" stroke-width="2.4" stroke-linecap="round" />
            <circle cx="100" cy="116" r="3.6" fill="#b93228" />
          </g>
          <circle cx="100" cy="100" r="5.2" fill="#2b3035" />
          <circle cx="100" cy="100" r="2.2" fill="#aeb5bc" />
        </g>
      </svg>`;
  }
  updateScene3dClockHands();
  if (scene3dClockTimer === null) {
    scene3dClockTimer = setInterval(updateScene3dClockHands, 250);
  }
}

function preloadScene3dUrl(url) {
  if (!url) return null;
  let entry = scene3dPreloaded.get(url);
  if (entry) return entry;
  const img = new Image();
  img.decoding = 'async';
  const promise = new Promise(resolve => {
    img.onload = () => resolve(true);
    img.onerror = () => resolve(false);
  });
  img.src = url;
  entry = { img, promise };
  scene3dPreloaded.set(url, entry);
  return entry;
}

function preloadScene3dAssets(cfg) {
  if (!cfg) return;
  const urls = new Set();
  if (cfg.bgLight) urls.add(cfg.bgLight);
  if (cfg.bgDark) urls.add(cfg.bgDark);
  if (cfg.styles) {
    for (const s of Object.values(cfg.styles)) {
      if (s.bgLight) urls.add(s.bgLight);
      if (s.bgDark) urls.add(s.bgDark);
      if (s.preview) urls.add(s.preview);
      if (s.toolSprites) {
        for (const sp of Object.values(s.toolSprites)) {
          if (sp) urls.add(sp);
        }
      }
    }
  }
  for (const url of urls) preloadScene3dUrl(url);
}

function setScene3dBgSafe(desiredBg) {
  if (!scene3dBgEl || !desiredBg) return;
  if (scene3dBgEl.getAttribute('src') === desiredBg) return;
  if (!scene3dBgEl.getAttribute('src') || !scene3dBgEl.complete) {
    scene3dBgEl.setAttribute('src', desiredBg);
    return;
  }
  const entry = preloadScene3dUrl(desiredBg);
  if (entry?.img?.complete) {
    scene3dBgEl.setAttribute('src', desiredBg);
    return;
  }
  const token = ++scene3dBgSwapToken;
  entry?.promise?.then(() => {
    if (token !== scene3dBgSwapToken) return;
    if (scene3dBgEl) scene3dBgEl.setAttribute('src', desiredBg);
  });
}

function getActiveScene3dStyle(cfg) {
  const styles = cfg?.styles;
  if (!styles) return null;
  if (styles[sceneStyle]) return styles[sceneStyle];
  const fallbackKey = cfg.defaultStyle || Object.keys(styles)[0];
  return styles[fallbackKey] || null;
}

function getActiveScene3dMetaUrl(cfg) {
  return getActiveScene3dStyle(cfg)?.metaUrl || cfg?.metaUrl || '';
}

function resolveSceneToolSprite(cfg, toolId, fallbackSprite) {
  const styleObj = getActiveScene3dStyle(cfg);
  if (styleObj?.toolSprites?.[toolId]) {
    return styleObj.toolSprites[toolId];
  }
  if (styleObj?.toolPrefix) {
    const v = cfg.toolVersion || 1;
    return `/assets/scenes/${cfg.id}/${styleObj.toolPrefix}${toolId}.webp?v=${v}`;
  }
  return fallbackSprite;
}

function updateSceneStyleBar() {
  const preset = activePreset();
  const cfg = preset?.scene3d;
  const styles = cfg?.styles || {};
  const isPl = language === 'pl';
  const bar = $('#scene-style-bar');
  if (bar) {
    bar.setAttribute('aria-label', isPl ? 'Strona lampki' : 'Lamp position');
    const lbl = bar.querySelector('.scene-style-label');
    if (lbl) lbl.textContent = isPl ? 'Lampa:' : 'Lamp:';
  }
  document.querySelectorAll('.scene-style-btn').forEach(btn => {
    const key = btn.dataset.sceneStyle;
    const active = key === sceneStyle;
    btn.setAttribute('aria-pressed', String(active));
    const entry = styles[key];
    if (entry) {
      btn.textContent = isPl ? entry.labelPl : entry.labelEn;
    }
  });
}

function applySceneStyle(nextKey, persist = true) {
  const cfg = activePreset()?.scene3d;
  const validKeys = cfg?.styles ? Object.keys(cfg.styles) : ['gouache', 'gouache-right'];
  sceneStyle = validKeys.includes(nextKey) ? nextKey : (cfg?.defaultStyle || validKeys[0] || 'gouache');
  document.documentElement.dataset.sceneStyle = sceneStyle;
  updateSceneStyleBar();
  if (persist) {
    try {
      localStorage.setItem('ttt-attorney-style-v1', sceneStyle);
    } catch {
      // Ignore storage errors
    }
  }
  if (cfg) ensureScene3dMeta(cfg);
  layoutScene3d();
  syncTurnMarkerHover(true);
}

function solveHomography(srcW, srcH, dst4) {
  const src4 = [
    [0, 0],
    [srcW, 0],
    [srcW, srcH],
    [0, srcH],
  ];
  const A = [];
  const b = [];
  for (let i = 0; i < 4; i++) {
    const [sx, sy] = src4[i];
    const [dx, dy] = dst4[i];
    A.push([sx, sy, 1, 0, 0, 0, -dx * sx, -dx * sy]);
    b.push(dx);
    A.push([0, 0, 0, sx, sy, 1, -dy * sx, -dy * sy]);
    b.push(dy);
  }
  const n = 8;
  for (let col = 0; col < n; col++) {
    let pivot = col;
    for (let row = col + 1; row < n; row++) {
      if (Math.abs(A[row][col]) > Math.abs(A[pivot][col])) pivot = row;
    }
    if (pivot !== col) {
      [A[col], A[pivot]] = [A[pivot], A[col]];
      [b[col], b[pivot]] = [b[pivot], b[col]];
    }
    const diag = A[col][col] || 1e-12;
    for (let row = col + 1; row < n; row++) {
      const f = A[row][col] / diag;
      if (!f) continue;
      for (let k = col; k < n; k++) A[row][k] -= f * A[col][k];
      b[row] -= f * b[col];
    }
  }
  const h = new Array(9);
  for (let row = n - 1; row >= 0; row--) {
    let sum = b[row];
    for (let k = row + 1; k < n; k++) sum -= A[row][k] * h[k];
    h[row] = sum / (A[row][row] || 1e-12);
  }
  h[8] = 1;
  const f = v => (Math.abs(v) < 1e-9 ? '0' : v.toFixed(7));
  const css = `matrix3d(${f(h[0])}, ${f(h[3])}, 0, ${f(h[6])}, ${f(h[1])}, ${f(h[4])}, 0, ${f(h[7])}, 0, 0, 1, 0, ${f(h[2])}, ${f(h[5])}, 0, 1)`;
  return { h, css };
}

function applyHomography(h, x, y) {
  const w = h[6] * x + h[7] * y + 1 || 1;
  return {
    x: (h[0] * x + h[1] * y + h[2]) / w,
    y: (h[3] * x + h[4] * y + h[5]) / w,
  };
}

function syncScene3dNotices(meta) {
  if (!scene3dNoticesEl) return;
  const notices = meta?.notices;
  if (!Array.isArray(notices) || notices.length === 0) {
    scene3dNoticesEl.replaceChildren();
    return;
  }
  const existing = new Map();
  scene3dNoticesEl.querySelectorAll('.scene3d-notice').forEach(el => {
    existing.set(el.dataset.noticeId, el);
  });
  const activeIds = new Set(notices.map(n => n.id));
  for (const [id, el] of existing) {
    if (!activeIds.has(id)) el.remove();
  }
  const isEn = language === 'en';
  for (const n of notices) {
    if (!n?.corners || n.corners.length !== 4) continue;
    let img = existing.get(n.id);
    if (!img) {
      img = document.createElement('img');
      img.className = 'scene3d-notice';
      img.dataset.noticeId = n.id;
      img.alt = '';
      img.decoding = 'async';
      scene3dNoticesEl.appendChild(img);
    }
    const desiredSrc = isEn ? (n.srcEn || n.srcPl) : (n.srcPl || n.srcEn);
    if (desiredSrc && img.getAttribute('src') !== desiredSrc) {
      img.setAttribute('src', desiredSrc);
    }
    const dst4 = n.corners.map(([u, v]) => [u * meta.width, v * meta.height]);
    const mat = solveHomography(n.logicalWidth, n.logicalHeight, dst4);
    img.style.width = `${n.logicalWidth}px`;
    img.style.height = `${n.logicalHeight}px`;
    img.style.transform = mat.css;
  }
}

function preloadScene3dNotices(meta) {
  if (!Array.isArray(meta?.notices)) return;
  for (const n of meta.notices) {
    if (n?.srcPl) preloadScene3dUrl(n.srcPl);
    if (n?.srcEn) preloadScene3dUrl(n.srcEn);
  }
  if (meta.window) {
    for (const key of ['farLight', 'farDark', 'midLight', 'midDark', 'nearLight', 'nearDark', 'condensationMap', 'breathCloud1', 'breathCloud2']) {
      if (meta.window[key]) preloadScene3dUrl(meta.window[key]);
    }
  }
}

function buildAlpineSnowflakesOnce() {
  if (!alpineSnowEl || alpineSnowReady) return;
  alpineSnowReady = true;
  const frag = document.createDocumentFragment();
  for (let i = 0; i < 34; i++) {
    const f = document.createElement('i');
    f.className = 'alpine-flake';
    const left = (i * 2.97 + (i % 5) * 3.1) % 100;
    const isStreak = i % 3 === 0;
    const w = isStreak ? 2.2 : 2.6 + (i % 3) * 1.0;
    const h = isStreak ? 10.5 + (i % 4) * 3.5 : w;
    const dur = 1.65 + (i % 6) * 0.32;
    const delay = -((i * 0.47) % dur);
    f.style.left = `${(left - 18).toFixed(2)}%`;
    f.style.width = `${w.toFixed(1)}px`;
    f.style.height = `${h.toFixed(1)}px`;
    f.style.opacity = (0.28 + (i % 4) * 0.14).toFixed(2);
    f.style.setProperty('--flake-dur', `${dur.toFixed(2)}s`);
    f.style.setProperty('--flake-delay', `${delay.toFixed(2)}s`);
    frag.appendChild(f);
  }
  alpineSnowEl.appendChild(frag);
}

function clearScene3dWindow() {
  if (alpineBreathTimeout !== null) {
    clearTimeout(alpineBreathTimeout);
    alpineBreathTimeout = null;
  }
  if (alpineBreathEndTimeout !== null) {
    clearTimeout(alpineBreathEndTimeout);
    alpineBreathEndTimeout = null;
  }
  if (alpineMaskRafId !== null) {
    cancelAnimationFrame(alpineMaskRafId);
    alpineMaskRafId = null;
  }
  if (alpineMaskStrokesEl) alpineMaskStrokesEl.replaceChildren();
  if (alpineBreathGroupEl) alpineBreathGroupEl.classList.remove('is-breathing');
  if (scene3dWindowWorldEl) scene3dWindowWorldEl.classList.remove('is-active');
  if (alpineMugSteamEl) alpineMugSteamEl.classList.remove('is-active');
  if (alpineVideoEl) alpineVideoEl.pause();
  boardInkLayerElement?.classList.remove('is-breath-fading');
}

function syncScene3dWindow(meta) {
  if (!scene3dWindowWorldEl || !meta?.window) {
    clearScene3dWindow();
    return null;
  }
  const win = meta.window;
  const hasVideo = Boolean(win.videoLight || win.videoDark);
  const bleed = hasVideo ? 0 : 18;
  const x0 = Math.max(0, Math.floor(win.u0 * meta.width) - bleed);
  const y0 = Math.max(0, Math.floor(win.v0 * meta.height) - bleed);
  const x1 = Math.min(meta.width, Math.ceil(win.u1 * meta.width) + bleed);
  const y1 = Math.min(meta.height, Math.ceil(win.v1 * meta.height) + bleed);
  const winW = Math.max(1, x1 - x0);
  const winH = Math.max(1, y1 - y0);

  scene3dWindowWorldEl.style.left = `${x0}px`;
  scene3dWindowWorldEl.style.top = `${y0}px`;
  scene3dWindowWorldEl.style.width = `${winW}px`;
  scene3dWindowWorldEl.style.height = `${winH}px`;
  scene3dWindowWorldEl.style.borderRadius = hasVideo ? '0px' : `${Math.round(win.radiusPx || 48)}px`;

  const isDark = theme === 'dark';
  if (alpineVideoEl && hasVideo) {
    const posterUrl = isDark ? (win.posterDark || win.posterLight) : (win.posterLight || win.posterDark);
    const videoUrl = isDark ? (win.videoDark || win.videoLight) : (win.videoLight || win.videoDark);
    if (posterUrl && alpineVideoEl.getAttribute('poster') !== posterUrl) {
      alpineVideoEl.setAttribute('poster', posterUrl);
    }
    if (videoUrl && alpineVideoEl.getAttribute('src') !== videoUrl) {
      alpineVideoEl.setAttribute('src', videoUrl);
      alpineVideoEl.load();
    }
    if (alpineReducedMotion?.matches || document.hidden) {
      alpineVideoEl.pause();
    } else {
      alpineVideoEl.play().catch(() => {});
    }
  }
  if (win.breathCloud1) scene3dWindowWorldEl.style.setProperty('--alpine-breath-1', `url("${win.breathCloud1}")`);
  if (win.breathCloud2) scene3dWindowWorldEl.style.setProperty('--alpine-breath-2', `url("${win.breathCloud2}")`);

  // Match SVG condensation mask strictly to #scene3d-window-world local pixel box!
  if (alpineCondensationMaskEl) {
    alpineCondensationMaskEl.setAttribute('width', String(winW));
    alpineCondensationMaskEl.setAttribute('height', String(winH));
  }
  if (alpineCondensationBaseEl && win.condensationMap) {
    if (alpineCondensationBaseEl.getAttribute('href') !== win.condensationMap) {
      alpineCondensationBaseEl.setAttribute('href', win.condensationMap);
    }
    alpineCondensationBaseEl.setAttribute('width', String(winW));
    alpineCondensationBaseEl.setAttribute('height', String(winH));
  }

  scene3dWindowWorldEl.classList.add('is-active');
  buildAlpineSnowflakesOnce();

  if (alpineMugSteamEl && meta.mugSteam) {
    alpineMugSteamEl.style.left = `${(meta.mugSteam.u * meta.width).toFixed(1)}px`;
    alpineMugSteamEl.style.top = `${(meta.mugSteam.v * meta.height).toFixed(1)}px`;
    alpineMugSteamEl.classList.add('is-active');
  }
  return { x0, y0, w: winW, h: winH };
}

function applyHomography(h, x, y) {
  const denom = h[6] * x + h[7] * y + h[8] || 1e-12;
  return [(h[0] * x + h[1] * y + h[2]) / denom, (h[3] * x + h[4] * y + h[5]) / denom];
}

function offsetWithinAncestor(el, ancestor) {
  let x = 0;
  let y = 0;
  let cur = el;
  while (cur && cur !== ancestor) {
    x += cur.offsetLeft || 0;
    y += cur.offsetTop || 0;
    cur = cur.offsetParent;
  }
  return { x, y };
}

function samplePathIntoWindowMask(srcPath, toLogicalFn, widthPx, outGroup, projFn, steps = 26) {
  if (!srcPath || !srcPath.getTotalLength) return;
  const totalLen = srcPath.getTotalLength();
  if (!(totalLen > 0.5)) return;
  const pathLenAttr = Number(srcPath.getAttribute('pathLength') || '100');
  const rawDash = srcPath.style.strokeDashoffset;
  let drawnFrac = 1;
  if (rawDash && rawDash !== '0' && rawDash !== '0px') {
    const off = Number(String(rawDash).replace('px', ''));
    if (Number.isFinite(off)) {
      drawnFrac = Math.max(0, Math.min(1, 1 - off / (pathLenAttr + 2)));
    }
  }
  if (drawnFrac <= 0.015) return;

  const endLen = totalLen * drawnFrac;
  const segs = Math.max(4, Math.round(steps * drawnFrac));
  let dStr = '';
  for (let i = 0; i <= segs; i++) {
    const pt = srcPath.getPointAtLength((i / segs) * endLen);
    const [lx, ly] = toLogicalFn(pt.x, pt.y);
    const [wx, wy] = projFn(lx, ly);
    dStr += (i === 0 ? 'M ' : ' L ') + wx.toFixed(1) + ' ' + wy.toFixed(1);
  }
  const mp = document.createElementNS(SVG_NS, 'path');
  mp.setAttribute('d', dStr);
  mp.setAttribute('fill', 'none');
  mp.setAttribute('stroke', 'black');
  mp.setAttribute('stroke-width', widthPx.toFixed(1));
  mp.setAttribute('stroke-linecap', 'round');
  mp.setAttribute('stroke-linejoin', 'round');
  outGroup.appendChild(mp);
}

function syncAlpineCondensationMask() {
  if (!alpineMaskStrokesEl) return;
  if (!scene3dActive || scene3dActive.id !== 'alpine' || !scene3dActive.H_right || !scene3dActive.windowBox || !spreadRightEl || !boardElement) {
    if (alpineMaskStrokesEl.childNodes.length) alpineMaskStrokesEl.replaceChildren();
    return;
  }
  const { H_right, canvasX, canvasY, scale, windowBox } = scene3dActive;
  if (scale <= 0) return;
  const projFn = (lx, ly) => {
    const [vx, vy] = applyHomography(H_right, lx, ly);
    return [
      (vx - canvasX) / scale - windowBox.x0,
      (vy - canvasY) / scale - windowBox.y0,
    ];
  };

  const bOff = offsetWithinAncestor(boardElement, spreadRightEl);
  const bW = boardElement.offsetWidth || 300;
  const bH = boardElement.offsetHeight || 300;
  const gridToLogical = (sx, sy) => [bOff.x + (sx / 300) * bW, bOff.y + (sy / 300) * bH];
  // Scale factor converting viewBox strokes into #scene3d-window-world pixels (~average local px/logical)
  const [pA0, pA1] = projFn(bOff.x, bOff.y);
  const [pB0, pB1] = projFn(bOff.x + bW, bOff.y + bH);
  const boardWinDiag = Math.hypot(pB0 - pA0, pB1 - pA1);
  const pxPerGridUnit = boardWinDiag / Math.hypot(300, 300);

  const frag = document.createDocumentFragment();
  if (boardGridElement) {
    boardGridElement.querySelectorAll('path').forEach(p => {
      const sw = Number(p.getAttribute('stroke-width') || 6.0);
      samplePathIntoWindowMask(p, gridToLogical, sw * pxPerGridUnit * 2.35, frag, projFn, 20);
    });
  }

  for (const st of cellStates) {
    if (!st.svgElement || !st.svgElement.isConnected || !st.button) continue;
    const cOff = offsetWithinAncestor(st.button, spreadRightEl);
    const cW = st.button.offsetWidth || 100;
    const cH = st.button.offsetHeight || 100;
    const mW = cW * 0.86;
    const mH = cH * 0.86;
    const mOx = cOff.x + (cW - mW) * 0.5;
    const mOy = cOff.y + (cH - mH) * 0.5;
    const pxPerCellUnit = (pxPerGridUnit * (300 / Math.max(1, bW))) * (mW / 100);

    const gEl = st.svgElement.querySelector('g');
    const ctm = gEl?.transform?.baseVal?.consolidate?.()?.matrix || null;
    const cellToLogical = (sx, sy) => {
      let x = sx;
      let y = sy;
      if (ctm) {
        x = ctm.a * sx + ctm.c * sy + ctm.e;
        y = ctm.b * sx + ctm.d * sy + ctm.f;
      }
      return [mOx + (x / 100) * mW, mOy + (y / 100) * mH];
    };

    st.svgElement.querySelectorAll('path.mark-stroke').forEach(p => {
      const sw = Number(p.getAttribute('stroke-width') || 10.0);
      samplePathIntoWindowMask(p, cellToLogical, sw * pxPerCellUnit * 1.62, frag, projFn, 28);
    });
  }

  if (boardStrikeElement) {
    boardStrikeElement.querySelectorAll('path.strike-stroke').forEach(p => {
      const sw = Number(p.getAttribute('stroke-width') || 9.6);
      samplePathIntoWindowMask(p, gridToLogical, sw * pxPerGridUnit * 1.90, frag, projFn, 24);
    });
  }

  alpineMaskStrokesEl.replaceChildren(frag);
}

function scheduleAlpineMaskSync() {
  if (!scene3dActive || scene3dActive.id !== 'alpine') return;
  if (alpineMaskRafId !== null) return;
  alpineMaskRafId = requestAnimationFrame(() => {
    alpineMaskRafId = null;
    syncAlpineCondensationMask();
  });
}

function ensureScene3dMeta(cfg) {
  const metaUrl = getActiveScene3dMetaUrl(cfg);
  if (!cfg?.id || !metaUrl) return;
  preloadScene3dAssets(cfg);
  if (scene3dMetaCache.has(metaUrl) || scene3dMetaPending.has(metaUrl)) return;
  const p = fetch(metaUrl)
    .then(resp => {
      if (!resp.ok) throw new Error(`Scene meta HTTP ${resp.status}`);
      return resp.json();
    })
    .then(meta => {
      scene3dMetaCache.set(metaUrl, meta);
      scene3dMetaPending.delete(metaUrl);
      preloadScene3dNotices(meta);
      layoutScene3d();
      syncTurnMarkerHover(true);
    })
    .catch(() => {
      scene3dMetaPending.delete(metaUrl);
    });
  scene3dMetaPending.set(metaUrl, p);
}

function getSceneToolDimensions(toolId, t) {
  if (t?.displayW && t?.displayH) {
    const w = Number(t.displayW);
    const h = Number(t.displayH);
    return { w, h, ax: w * (t.tipAnchorX ?? 0.5), ay: h * (t.tipAnchorY ?? 0.96) };
  }
  if (toolId === 'office-eraser') {
    return { w: 204, h: 108, ax: 102, ay: 54 };
  }
  if (toolId === 'exec-pencil') {
    return { w: 88, h: 557, ax: 44, ay: 534.7 };
  }
  if (toolId === 'fountain-pen' || toolId === 'burgundy-pen') {
    return { w: 81, h: 486, ax: 40.5, ay: 466.56 };
  }
  const w = Number(t?.spriteW || 88);
  const h = Number(t?.spriteH || 480);
  return { w, h, ax: w * (t?.tipAnchorX ?? 0.5), ay: h * (t?.tipAnchorY ?? 0.96) };
}

function clearScene3dLayout() {
  delete document.documentElement.dataset.scene3d;
  scene3dActive = null;
  if (spreadLeftEl) spreadLeftEl.style.transform = '';
  if (spreadRightEl) spreadRightEl.style.transform = '';
  if (scene3dCanvasEl) {
    scene3dCanvasEl.style.transform = '';
    scene3dCanvasEl.style.width = '';
    scene3dCanvasEl.style.height = '';
  }
  if (scene3dRestToolsEl) scene3dRestToolsEl.replaceChildren();
  if (scene3dNoticesEl) scene3dNoticesEl.replaceChildren();
  clearScene3dWindow();
  stopScene3dClock();
}

function layoutScene3d() {
  const preset = activePreset();
  const cfg = preset?.scene3d;
  const vw = window.innerWidth || 0;
  const vh = window.innerHeight || 0;
  const isGallery = document.querySelector('.variant-gallery') !== null;

  if (!cfg || isGallery || vw < (cfg.minViewportW || 961) || vh < (cfg.minViewportH || 540)) {
    if (document.documentElement.dataset.scene3d) clearScene3dLayout();
    return;
  }

  const metaUrl = getActiveScene3dMetaUrl(cfg);
  const meta = scene3dMetaCache.get(metaUrl);
  if (!meta) {
    if (document.documentElement.dataset.scene3d) clearScene3dLayout();
    ensureScene3dMeta(cfg);
    return;
  }

  document.documentElement.dataset.scene3d = 'active';
  const coverScale = Math.max(vw / meta.width, vh / meta.height);
  const sb = meta.safeBox || { uMin: 0.04, uMax: 0.96, vMin: 0.04, vMax: 0.96 };
  const safeW = (sb.uMax - sb.uMin) * meta.width;
  const safeH = (sb.vMax - sb.vMin) * meta.height;
  const safeScale = Math.min(vw / safeW, vh / safeH);
  const scale = Math.min(coverScale, safeScale);
  const canvasX = (vw - meta.width * scale) / 2;
  const canvasY = (vh - meta.height * scale) / 2;

  if (scene3dCanvasEl) {
    scene3dCanvasEl.style.width = `${meta.width}px`;
    scene3dCanvasEl.style.height = `${meta.height}px`;
    scene3dCanvasEl.style.transform = `translate(${canvasX.toFixed(2)}px, ${canvasY.toFixed(2)}px) scale(${scale.toFixed(6)})`;
  }

  const styleObj = getActiveScene3dStyle(cfg);
  const desiredBg = theme === 'dark'
    ? (styleObj?.bgDark || cfg.bgDark)
    : (styleObj?.bgLight || cfg.bgLight);
  setScene3dBgSafe(desiredBg);
  syncScene3dNotices(meta);
  const windowBox = syncScene3dWindow(meta);
  syncScene3dClock(meta);

  document.querySelectorAll('#tool-stage image[data-tool-sprite]').forEach(imgEl => {
    const toolId = imgEl.dataset.toolSprite;
    if (!meta.tools || !Object.prototype.hasOwnProperty.call(meta.tools, toolId)) return;
    const spriteUrl = resolveSceneToolSprite(cfg, toolId, meta.tools[toolId]?.sprite || imgEl.getAttribute('href'));
    if (spriteUrl && imgEl.getAttribute('href') !== spriteUrl) {
      imgEl.setAttribute('href', spriteUrl);
    }
  });

  const toDst = corners => corners.map(([u, v]) => [
    canvasX + u * meta.width * scale,
    canvasY + v * meta.height * scale,
  ]);

  const leftM = solveHomography(meta.leftPane.logicalWidth, meta.leftPane.logicalHeight, toDst(meta.leftPane.corners));
  const rightM = solveHomography(meta.rightPane.logicalWidth, meta.rightPane.logicalHeight, toDst(meta.rightPane.corners));

  if (spreadLeftEl) spreadLeftEl.style.transform = leftM.css;
  if (spreadRightEl) spreadRightEl.style.transform = rightM.css;

  const restTools = {};
  if (scene3dRestToolsEl && meta.tools) {
    const existing = new Map();
    scene3dRestToolsEl.querySelectorAll('.scene3d-rest-tool').forEach(el => {
      existing.set(el.dataset.restTool, el);
    });
    const activeIds = new Set(Object.keys(meta.tools));
    for (const [id, el] of existing) {
      if (!activeIds.has(id)) el.remove();
    }
    for (const [toolId, t] of Object.entries(meta.tools)) {
      const tipX = t.tipU * meta.width;
      const tipY = t.tipV * meta.height;
      const { w, h, ax, ay } = getSceneToolDimensions(toolId, t);
      let img = existing.get(toolId);
      if (!img) {
        img = document.createElement('img');
        img.className = 'scene3d-rest-tool';
        img.dataset.restTool = toolId;
        img.alt = '';
        img.decoding = 'async';
        scene3dRestToolsEl.appendChild(img);
      }
      const resolvedSprite = resolveSceneToolSprite(cfg, toolId, t.sprite);
      if (img.getAttribute('src') !== resolvedSprite) img.setAttribute('src', resolvedSprite);
      img.style.width = `${w}px`;
      img.style.height = `${h}px`;
      img.style.transformOrigin = `${ax}px ${ay}px`;
      img.style.transform = `translate(${(tipX - ax).toFixed(2)}px, ${(tipY - ay).toFixed(2)}px) rotate(${t.angleDeg.toFixed(2)}deg)`;
      img.classList.toggle('is-lifted', Boolean(TOOL_ACTORS[toolId]?.active));

      restTools[toolId] = {
        x: canvasX + tipX * scale,
        y: canvasY + tipY * scale,
        angle: t.angleDeg,
        z: 0,
        scale,
        offscreen: false,
      };
    }
  }

  scene3dActive = {
    id: cfg.id,
    meta,
    scale,
    canvasX,
    canvasY,
    windowBox,
    H_left: leftM.h,
    H_right: rightM.h,
    restTools,
  };
  if (cfg.id === 'alpine') {
    scheduleAlpineMaskSync();
  }
}

const PRESETS_API = window.TTT_PRESETS || {
  PRESETS: [
    {
      id: 'school-desk',
      namePl: 'Szkolna ławka',
      nameEn: 'School Desk',
      descPl: 'Jasny laminat · zszywany zeszyt, ołówek, flamastry i gumka',
      descEn: 'Light birch laminate · stitched notebook, pencil, markers & eraser',
      deskStyle: 'school-laminate',
      notebookStyle: 'school-stitched',
      paper: 'grid-margin',
      holes: 'off',
      gridStyle: 'pencil',
      markStyle: 'marker',
      eraserStyle: 'school-classic',
      erasePattern: 'diag-zigzag',
      tools: {
        grid: 'hb-pencil',
        x: 'blue-marker',
        o: 'red-marker',
        erase: 'eraser',
        strikeX: 'blue-marker',
        strikeO: 'red-marker',
      },
    },
  ],
  DEFAULT_PRESET_ID: 'school-desk',
  getPresetById(id) {
    return this.PRESETS.find(p => p.id === id) || this.PRESETS[0];
  },
  getThemeTools(id) {
    return { ...this.getPresetById(id).tools };
  },
};

const PRESETS = PRESETS_API.PRESETS;
const DEFAULT_PRESET_ID = PRESETS_API.DEFAULT_PRESET_ID;
const getPresetById = id => PRESETS_API.getPresetById(id);
const getThemeTools = id => PRESETS_API.getThemeTools(id);

let appliedPresetId = DEFAULT_PRESET_ID;
let previewPresetIdx = 0;

function activePreset() {
  return getPresetById(appliedPresetId);
}

function activeTools() {
  return getThemeTools(appliedPresetId);
}

const TOOL_ACTORS = {};

function ensureToolActorElement(toolId) {
  let actor = $(`#actor-${toolId}`);
  if (!actor && toolStageEl) {
    actor = document.createElementNS(SVG_NS, 'g');
    actor.id = `actor-${toolId}`;
    actor.setAttribute('class', 'tool-actor');
    actor.setAttribute('opacity', '0');

    const shadowGroup = document.createElementNS(SVG_NS, 'g');
    shadowGroup.setAttribute('class', 'tool-shadow-group');
    shadowGroup.setAttribute('opacity', '0.48');
    shadowGroup.setAttribute('filter', 'url(#tool-shadow-blur-low)');
    const shadowUse = document.createElementNS(SVG_NS, 'use');
    shadowUse.setAttribute('href', `#tool-${toolId}-shadow`);
    shadowGroup.appendChild(shadowUse);

    const bodyGroup = document.createElementNS(SVG_NS, 'g');
    bodyGroup.setAttribute('class', 'tool-body-group');
    const bodyUse = document.createElementNS(SVG_NS, 'use');
    bodyUse.setAttribute('href', `#tool-${toolId}-3d`);
    bodyGroup.appendChild(bodyUse);

    actor.append(shadowGroup, bodyGroup);
    toolStageEl.appendChild(actor);
  }
  return actor;
}

function initToolActors() {
  const uniqueTools = new Set();
  for (const preset of PRESETS) {
    if (!preset?.tools) continue;
    for (const toolId of Object.values(preset.tools)) {
      if (toolId) uniqueTools.add(toolId);
    }
  }
  for (const toolId of uniqueTools) {
    const actor = ensureToolActorElement(toolId);
    TOOL_ACTORS[toolId] = {
      name: toolId,
      actor,
      shadow: actor?.querySelector('.tool-shadow-group') || null,
      body: actor?.querySelector('.tool-body-group') || null,
      deskEl: $(`#desk-${toolId}`),
      restFrame: $(`#rest-${toolId}-frame`),
      rafId: null,
      token: 0,
      pose: null,
      active: false,
      mode: 'idle',
      targetPose: null,
      restCallbacks: [],
      blurFilter: '',
    };
  }
}

function clearHandoffTimeout() {
  if (handoffTimeout !== null) {
    clearTimeout(handoffTimeout);
    handoffTimeout = null;
  }
}

function scheduleHandoff(delayMs, fn) {
  clearHandoffTimeout();
  const token = boardTransitionId;
  if (delayMs <= 0 || prefersReducedMotion()) {
    fn?.();
    return;
  }
  handoffTimeout = setTimeout(() => {
    handoffTimeout = null;
    if (token !== boardTransitionId) return;
    fn?.();
  }, delayMs);
}

function isAnyOtherToolActive(exceptName = null) {
  return Object.values(TOOL_ACTORS).some(s => s.name !== exceptName && (s.active || s.mode !== 'idle'));
}

function prefersReducedMotion() {
  return Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
}

function syncToolStageViewBox() {
  if (!toolStageEl) return;
  toolStageEl.setAttribute('viewBox', `0 0 ${Math.max(1, window.innerWidth)} ${Math.max(1, window.innerHeight)}`);
}

function isDesktopPropsVisible() {
  return Boolean(scene3dActive || (deskPropsEl && getComputedStyle(deskPropsEl).display !== 'none'));
}

function getPropScale() {
  if (scene3dActive?.scale) return scene3dActive.scale;
  const sheetW = sheetElement?.getBoundingClientRect().width || 708;
  return Math.max(0.64, Math.min(1.25, sheetW / 708));
}

function transformPathPoint(pathEl, svgEl, pt) {
  const g = pathEl?.parentElement;
  if (g && g !== svgEl && g.tagName?.toLowerCase() === 'g') {
    const m = g.transform?.baseVal?.consolidate()?.matrix;
    if (m) return { x: m.a * pt.x + m.c * pt.y + m.e, y: m.b * pt.x + m.d * pt.y + m.f };
  }
  return pt;
}

function getScreenPoint(svgEl, svgX, svgY) {
  if (scene3dActive && spreadRightEl?.contains(svgEl)) {
    const host = svgEl.closest('.cell') || boardStageElement;
    if (host) {
      let lx = 0;
      let ly = 0;
      let cur = host;
      while (cur && cur !== spreadRightEl) {
        lx += cur.offsetLeft;
        ly += cur.offsetTop;
        cur = cur.offsetParent;
      }
      if (cur === spreadRightEl) {
        const hw = host.clientWidth || 1;
        const hh = host.clientHeight || 1;
        const ratio = host === boardStageElement ? 1.0 : 0.86;
        const padX = hw * (1 - ratio) * 0.5;
        const padY = hh * (1 - ratio) * 0.5;
        const vb = svgEl.viewBox?.baseVal;
        const vbX = vb?.x || 0;
        const vbY = vb?.y || 0;
        const vbW = vb?.width || 100;
        const vbH = vb?.height || 100;
        const px = lx + padX + ((svgX - vbX) / vbW) * hw * ratio;
        const py = ly + padY + ((svgY - vbY) / vbH) * hh * ratio;
        return applyHomography(scene3dActive.H_right, px, py);
      }
    }
  }
  const ctm = svgEl?.getScreenCTM();
  if (!ctm) return null;
  return {
    x: ctm.a * svgX + ctm.c * svgY + ctm.e,
    y: ctm.b * svgX + ctm.d * svgY + ctm.f,
  };
}

function lerpAngleDeg(a, b, t) {
  const delta = ((((b - a) % 360) + 540) % 360) - 180;
  return a + delta * t;
}

function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function isDeskToolVisible(state) {
  if (!isDesktopPropsVisible() || !state?.deskEl) return false;
  if (typeof state.deskEl.checkVisibility === 'function') {
    return state.deskEl.checkVisibility({ checkVisibilityCSS: true });
  }
  const group = state.deskEl.closest('.desk-prop-group');
  return (!group || getComputedStyle(group).display !== 'none') && getComputedStyle(state.deskEl).display !== 'none';
}

function getRestingPose(name) {
  if (scene3dActive?.restTools?.[name]) {
    return { ...scene3dActive.restTools[name] };
  }
  const state = TOOL_ACTORS[name];
  if (state && isDeskToolVisible(state)) {
    const ctm = state.restFrame?.getScreenCTM();
    if (ctm) {
      return {
        x: ctm.e,
        y: ctm.f,
        angle: Math.atan2(ctm.b, ctm.a) * (180 / Math.PI),
        z: 0,
        scale: Math.hypot(ctm.a, ctm.b) || getPropScale(),
        offscreen: false,
      };
    }
  }
  const scale = getPropScale();
  const rect = (boardStageElement || boardElement || sheetElement)?.getBoundingClientRect();
  const vw = window.innerWidth || 390;
  const vh = window.innerHeight || 844;
  const midY = rect ? rect.top + rect.height * 0.45 : vh * 0.55;
  const tools = activeTools();
  if (name === tools.erase && name !== tools.x && name !== tools.o) {
    return { x: -165, y: rect ? rect.bottom - 30 : vh * 0.72, angle: -24, z: 0.9, scale, offscreen: true };
  }
  if (name === tools.grid && name !== tools.x && name !== tools.o) {
    return { x: -115, y: rect ? rect.top + 60 : vh * 0.42, angle: 28, z: 0.9, scale, offscreen: true };
  }
  const isXTool = name === tools.x || name === tools.strikeX;
  const rightY = isXTool ? midY - 30 : midY + 25;
  return { x: vw + 125, y: rightY, angle: isXTool ? 24 : 30, z: 0.9, scale, offscreen: true };
}

function setActorVisible(state, visible) {
  if (!state?.actor) return;
  if (visible) {
    for (const other of Object.values(TOOL_ACTORS)) {
      if (other === state) continue;
      if (other.active || other.mode !== 'idle' || other.actor?.getAttribute('opacity') !== '0') {
        cancelActorAnim(other.name, true);
        other.mode = 'idle';
        other.targetPose = null;
        other.pose = null;
        other.active = false;
        if (other.actor) other.actor.setAttribute('opacity', '0');
        other.deskEl?.classList.remove('is-lifted');
        scene3dRestToolsEl?.querySelector(`[data-rest-tool="${other.name}"]`)?.classList.remove('is-lifted');
      }
    }
  }
  state.active = visible;
  state.actor.setAttribute('opacity', visible ? '1' : '0');
  state.deskEl?.classList.toggle('is-lifted', visible && isDeskToolVisible(state));
  const sceneRestEl = scene3dRestToolsEl?.querySelector(`[data-rest-tool="${state.name}"]`);
  sceneRestEl?.classList.toggle('is-lifted', Boolean(visible && scene3dActive));
}

function getPencilEraserTailLen(toolId) {
  if (toolId === 'exec-pencil') return scene3dActive ? 512 : 458;
  return 0;
}

function makeTailContactPose(ex, ey, angleDeg, z, scale, tailLen) {
  const bScale = scale * (1 + 0.085 * Math.max(0, Math.min(1.25, z || 0)));
  const rad = (angleDeg * Math.PI) / 180;
  return {
    x: ex - tailLen * Math.sin(rad) * bScale,
    y: ey + tailLen * Math.cos(rad) * bScale,
    angle: angleDeg,
    z,
    scale,
  };
}

function applyActorPose(state, pose) {
  if (!state?.body || !state?.shadow) return;
  state.pose = { ...pose };
  const s = pose.scale || getPropScale();
  const z = Math.max(0, Math.min(1.25, pose.z || 0));
  const bScale = s * (1 + 0.085 * z);
  const shScale = s * (1 + 0.14 * z);
  const sx = pose.x - (3 + 22 * z) * s;
  const sy = pose.y + (5 + 32 * z) * s;
  const shOpacity = Math.max(0.16, 0.48 - 0.19 * z);
  const blur = z < 0.24 ? 'url(#tool-shadow-blur-low)' : z < 0.66 ? 'url(#tool-shadow-blur-mid)' : 'url(#tool-shadow-blur-high)';
  if (state.blurFilter !== blur) {
    state.shadow.setAttribute('filter', blur);
    state.blurFilter = blur;
  }
  state.shadow.setAttribute('opacity', shOpacity.toFixed(2));
  state.shadow.setAttribute('transform', `translate(${sx.toFixed(1)} ${sy.toFixed(1)}) rotate(${pose.angle.toFixed(1)}) scale(${shScale.toFixed(3)})`);
  state.body.setAttribute('transform', `translate(${pose.x.toFixed(1)} ${pose.y.toFixed(1)}) rotate(${pose.angle.toFixed(1)}) scale(${bScale.toFixed(3)})`);
}

function cancelActorAnim(name, clearCallbacks = true) {
  const state = TOOL_ACTORS[name];
  if (!state) return;
  state.token++;
  if (clearCallbacks) state.restCallbacks = [];
  if (state.rafId !== null) {
    cancelAnimationFrame(state.rafId);
    state.rafId = null;
  }
}

function flushRestCallbacks(state) {
  const cbs = state.restCallbacks?.splice(0) || [];
  for (const cb of cbs) cb?.();
}

function cancelAllTools() {
  for (const name of Object.keys(TOOL_ACTORS)) {
    const state = TOOL_ACTORS[name];
    cancelActorAnim(name, true);
    state.mode = 'idle';
    state.targetPose = null;
    state.pose = null;
    setActorVisible(state, false);
  }
}

function animatePoseTween(state, fromPose, toPose, durationMs, arcZ = 0, onDone = null, preserveRestCallbacks = false) {
  cancelActorAnim(state.name, !preserveRestCallbacks);
  syncToolStageViewBox();
  const token = state.token;
  setActorVisible(state, true);
  if (durationMs <= 16 || prefersReducedMotion()) {
    applyActorPose(state, toPose);
    onDone?.(true);
    return;
  }
  const start = performance.now();
  const step = now => {
    if (token !== state.token) return;
    const raw = Math.min(1, (now - start) / durationMs);
    const t = easeInOutCubic(raw);
    const zLift = Math.sin(raw * Math.PI) * arcZ;
    applyActorPose(state, {
      x: fromPose.x + (toPose.x - fromPose.x) * t,
      y: fromPose.y + (toPose.y - fromPose.y) * t,
      angle: lerpAngleDeg(fromPose.angle, toPose.angle, t),
      z: fromPose.z + (toPose.z - fromPose.z) * t + zLift,
      scale: fromPose.scale + (toPose.scale - fromPose.scale) * t,
    });
    if (raw < 1) {
      state.rafId = requestAnimationFrame(step);
    } else {
      state.rafId = null;
      onDone?.(true);
    }
  };
  state.rafId = requestAnimationFrame(step);
}

function returnToolToRest(name, durationMs = 200, onDone = null) {
  const state = TOOL_ACTORS[name];
  if (!state) {
    onDone?.();
    return;
  }
  if (onDone) state.restCallbacks.push(onDone);
  if (!state.active || !state.pose) {
    state.mode = 'idle';
    setActorVisible(state, false);
    flushRestCallbacks(state);
    return;
  }
  if (state.mode === 'returning' && !prefersReducedMotion()) {
    return;
  }
  if (prefersReducedMotion()) {
    const cbs = state.restCallbacks.splice(0);
    cancelActorAnim(name, true);
    state.mode = 'idle';
    state.pose = null;
    setActorVisible(state, false);
    for (const cb of cbs) cb?.();
    return;
  }
  const rest = getRestingPose(name);
  state.mode = 'returning';
  const from = { ...state.pose };
  animatePoseTween(state, from, rest, durationMs, rest.offscreen ? 0.1 : 0.45, () => {
    state.mode = 'idle';
    state.pose = null;
    setActorVisible(state, false);
    flushRestCallbacks(state);
  }, true);
}

function getTurnMarkerHoverPose(name) {
  const scale = getPropScale();
  const rect = (boardStageElement || boardElement)?.getBoundingClientRect();
  if (!rect) return null;
  const activeHovered = (hoveredCellButton && boardElement?.contains(hoveredCellButton))
    ? hoveredCellButton
    : boardElement?.querySelector('.cell:hover');
  if (
    activeHovered
    && finePointerQuery?.matches
    && !busy
    && !finished
    && activeHovered.getAttribute('aria-disabled') !== 'true'
  ) {
    const cr = activeHovered.getBoundingClientRect();
    return {
      x: cr.left + cr.width * 0.5 + 24 * scale,
      y: cr.top + cr.height * 0.5 - 12 * scale,
      angle: 31,
      z: 0.72,
      scale,
    };
  }
  const vw = window.innerWidth || 390;
  const edgeLimit = isDesktopPropsVisible() ? rect.right + 28 * scale : Math.min(vw - 20, rect.right + 18 * scale);
  return {
    x: edgeLimit,
    y: rect.top + rect.height * (name === activeTools().x ? 0.44 : 0.54),
    angle: 36,
    z: 0.88,
    scale,
  };
}

function steerMarkerHover(name, durationMs = 210) {
  const state = TOOL_ACTORS[name];
  if (!state) return;
  const target = getTurnMarkerHoverPose(name);
  if (!target) return;
  state.targetPose = target;
  if (state.mode === 'drawing') return;
  const startPose = state.active && state.pose ? { ...state.pose } : getRestingPose(name);
  state.mode = 'hover';
  animatePoseTween(state, startPose, target, durationMs, startPose.z < 0.25 ? 0.35 : 0.08, () => {
    state.mode = 'hover';
  });
}

function followMarkerHoverSmoothly(name) {
  const state = TOOL_ACTORS[name];
  if (!state || state.mode !== 'hover' || prefersReducedMotion()) return;
  const target = getTurnMarkerHoverPose(name);
  if (!target) return;
  state.targetPose = target;
  if (!state.active || !state.pose) {
    steerMarkerHover(name, 200);
    return;
  }
  if (state.rafId !== null) return;
  syncToolStageViewBox();
  const token = state.token;
  let lastNow = performance.now();
  const tick = now => {
    if (token !== state.token || state.mode !== 'hover') {
      state.rafId = null;
      return;
    }
    const dt = Math.min(48, Math.max(8, now - lastNow));
    lastNow = now;
    const alpha = 1 - Math.exp(-dt * 0.018);
    const cur = state.pose;
    const dst = state.targetPose;
    const next = {
      x: cur.x + (dst.x - cur.x) * alpha,
      y: cur.y + (dst.y - cur.y) * alpha,
      angle: lerpAngleDeg(cur.angle, dst.angle, alpha),
      z: cur.z + (dst.z - cur.z) * alpha,
      scale: cur.scale + (dst.scale - cur.scale) * alpha,
    };
    const rem = Math.hypot(dst.x - next.x, dst.y - next.y) + Math.abs(dst.z - next.z) * 18;
    if (rem < 0.45) {
      applyActorPose(state, dst);
      state.rafId = null;
      return;
    }
    applyActorPose(state, next);
    state.rafId = requestAnimationFrame(tick);
  };
  state.rafId = requestAnimationFrame(tick);
}

function getActiveTurnMarkerName() {
  const tools = activeTools();
  const expectedTurnTool = currentPlayer === 1 ? tools.x : tools.o;
  const nonTurnToolBusy = Object.values(TOOL_ACTORS).some(
    s => s.active && s.name !== expectedTurnTool && (s.mode === 'erasing' || s.mode === 'drawing' || s.name === tools.erase || s.name === tools.grid),
  );
  if (
    finished
    || gridTransitionActive
    || strikeInFlight
    || markAnimInFlight
    || boardStageElement?.classList.contains('is-erasing')
    || boardGridElement?.classList.contains('is-drawing')
    || nonTurnToolBusy
  ) {
    return null;
  }
  if (mode === 'ai') {
    return replay && replayTimer && replay.move < replay.data.games[replay.game].moves.length
      ? expectedTurnTool
      : null;
  }
  return expectedTurnTool;
}

function syncTurnMarkerHover(fast = false) {
  if (prefersReducedMotion()) {
    for (const marker of Object.keys(TOOL_ACTORS)) {
      const state = TOOL_ACTORS[marker];
      if (state && state.mode !== 'drawing' && state.mode !== 'erasing') returnToolToRest(marker, 0);
    }
    return;
  }
  const activeName = getActiveTurnMarkerName();
  for (const marker of Object.keys(TOOL_ACTORS)) {
    const state = TOOL_ACTORS[marker];
    if (!state || state.mode === 'drawing' || state.mode === 'erasing' || marker === activeName) continue;
    if (state.active || state.mode !== 'idle') {
      returnToolToRest(marker, fast ? 140 : 175, () => {
        scheduleHandoff(55, () => syncTurnMarkerHover(fast));
      });
    }
  }
  if (!activeName) return;
  const activeState = TOOL_ACTORS[activeName];
  if (!activeState || activeState.mode === 'drawing' || activeState.mode === 'erasing') return;
  if (isAnyOtherToolActive(activeName)) return;
  steerMarkerHover(activeName, fast ? 140 : 200);
}

function traceSvgStrokeWithTool(name, svgEl, mainPath, companionPaths, durationMs, settleScale = 1, onComplete = null, prevPtRef = null) {
  const state = TOOL_ACTORS[name];
  if (!state || !svgEl || !mainPath || prefersReducedMotion()) {
    mainPath.style.strokeDashoffset = '0';
    companionPaths.forEach(p => { p.style.strokeDashoffset = '0'; });
    onComplete?.();
    return;
  }
  const totalLen = mainPath.getTotalLength();
  const dashMax = Number(mainPath.getAttribute('pathLength') || '100') + 6;
  const p0 = transformPathPoint(mainPath, svgEl, mainPath.getPointAtLength(0));
  const startScreen = getScreenPoint(svgEl, p0.x, p0.y);
  if (!startScreen) {
    mainPath.style.strokeDashoffset = '0';
    companionPaths.forEach(p => { p.style.strokeDashoffset = '0'; });
    onComplete?.();
    return;
  }
  const scale = getPropScale() * settleScale;
  const startPose = state.active && state.pose ? { ...state.pose } : getRestingPose(name);
  const angleDelta = Math.abs(((((31 - (startPose.angle ?? 31)) % 360) + 540) % 360) - 180);
  const isFlip = angleDelta > 90;
  const flyMs = isFlip ? 210 : (prevPtRef?.isFirst ? 115 : 44);
  const hopZ = isFlip ? 0.62 : (prevPtRef?.isFirst ? 0.55 : 0.34);
  const touchPose = { x: startScreen.x, y: startScreen.y, angle: 31, z: 0, scale };

  state.mode = 'drawing';
  animatePoseTween(state, startPose, touchPose, flyMs, hopZ, ok => {
    if (!ok) return;
    const token = state.token;
    const strokeStart = performance.now();
    const step = now => {
      if (token !== state.token) return;
      const raw = Math.min(1, (now - strokeStart) / durationMs);
      const t = 0.25 * raw + 0.75 * easeInOutCubic(raw);
      const pt = transformPathPoint(mainPath, svgEl, mainPath.getPointAtLength(t * totalLen));
      const ptNext = transformPathPoint(mainPath, svgEl, mainPath.getPointAtLength(Math.min(totalLen, t * totalLen + 3)));
      const scr = getScreenPoint(svgEl, pt.x, pt.y) || startScreen;
      const dx = ptNext.x - pt.x;
      const dy = ptNext.y - pt.y;
      const tilt = 31 + Math.max(-6, Math.min(6, dx * 0.35 - dy * 0.2));
      applyActorPose(state, { x: scr.x, y: scr.y, angle: tilt, z: 0, scale });
      mainPath.style.strokeDashoffset = (dashMax * (1 - t)).toFixed(2);
      const compT = Math.max(0, Math.min(1, (t - 0.06) / 0.94));
      const compOff = (dashMax * (1 - compT)).toFixed(2);
      for (const comp of companionPaths) comp.style.strokeDashoffset = compOff;
      if (raw < 1) {
        state.rafId = requestAnimationFrame(step);
      } else {
        state.rafId = null;
        mainPath.style.strokeDashoffset = '0';
        for (const comp of companionPaths) comp.style.strokeDashoffset = '0';
        onComplete?.();
      }
    };
    state.rafId = requestAnimationFrame(step);
  });
}

function animateStrokeNoTool(mainPath, companionPaths, durationMs, onComplete = null, tokenRef = null) {
  if (!mainPath || prefersReducedMotion()) {
    if (mainPath) mainPath.style.strokeDashoffset = '0';
    companionPaths.forEach(p => { p.style.strokeDashoffset = '0'; });
    scheduleAlpineMaskSync();
    onComplete?.();
    return;
  }
  const dashMax = Number(mainPath.getAttribute('pathLength') || '100') + 6;
  const start = performance.now();
  const isAlpine = scene3dActive?.id === 'alpine';
  const step = now => {
    if (tokenRef !== null && tokenRef !== boardTransitionId) return;
    const raw = Math.min(1, (now - start) / durationMs);
    const t = 0.2 * raw + 0.8 * easeInOutCubic(raw);
    mainPath.style.strokeDashoffset = (dashMax * (1 - t)).toFixed(2);
    const compT = Math.max(0, Math.min(1, (t - 0.06) / 0.94));
    const compOff = (dashMax * (1 - compT)).toFixed(2);
    for (const comp of companionPaths) comp.style.strokeDashoffset = compOff;
    if (isAlpine) syncAlpineCondensationMask();
    if (raw < 1) {
      requestAnimationFrame(step);
    } else {
      mainPath.style.strokeDashoffset = '0';
      for (const comp of companionPaths) comp.style.strokeDashoffset = '0';
      if (isAlpine) syncAlpineCondensationMask();
      onComplete?.();
    }
  };
  requestAnimationFrame(step);
}

function animateGridWithPencil(size, pairs, onDone = null) {
  const gridTool = activeTools().grid;
  const state = gridTool ? TOOL_ACTORS[gridTool] : null;
  if (!pairs.length || prefersReducedMotion()) {
    boardGridElement?.classList.remove('is-drawing', 'is-tool-driven');
    gridTransitionActive = false;
    scheduleAlpineMaskSync();
    onDone?.();
    return 0;
  }
  if (!gridTool) {
    // Pure finger-wipe sequential stroke reveal (no floating tool sprite)
    gridTransitionActive = true;
    const strokeDur = size === 3 ? 115 : size === 5 ? 62 : 34;
    const totalEst = pairs.length * strokeDur + 60;
    boardGridElement.classList.add('is-drawing', 'is-tool-driven');
    for (const { main, grain } of pairs) {
      main.style.strokeDashoffset = '106';
      if (grain) grain.style.strokeDashoffset = '106';
    }
    const token = boardTransitionId;
    let idx = 0;
    const nextLine = () => {
      if (token !== boardTransitionId) return;
      if (idx >= pairs.length) {
        boardGridElement?.classList.remove('is-drawing', 'is-tool-driven');
        gridTransitionActive = false;
        scheduleAlpineMaskSync();
        onDone?.();
        return;
      }
      const { main, grain } = pairs[idx++];
      animateStrokeNoTool(main, grain ? [grain] : [], strokeDur, nextLine, token);
    };
    nextLine();
    return totalEst;
  }
  if (!state?.actor) {
    boardGridElement?.classList.remove('is-drawing', 'is-tool-driven');
    gridTransitionActive = false;
    onDone?.();
    return 0;
  }
  gridTransitionActive = true;
  const strokeDur = size === 3 ? 85 : size === 5 ? 46 : 26;
  const totalEst = 115 + pairs.length * (strokeDur + 44) + 180 + 95;
  boardGridElement.classList.add('is-drawing', 'is-tool-driven');
  for (const { main, grain } of pairs) {
    main.style.strokeDashoffset = '104';
    if (grain) grain.style.strokeDashoffset = '104';
  }
  const token = boardTransitionId;
  let idx = 0;
  const nextLine = () => {
    if (token !== boardTransitionId) return;
    if (idx >= pairs.length) {
      boardGridElement?.classList.remove('is-drawing', 'is-tool-driven');
      returnToolToRest(gridTool, 180, () => {
        if (token !== boardTransitionId) return;
        scheduleHandoff(95, () => {
          gridTransitionActive = false;
          if (onDone) onDone();
          else syncTurnMarkerHover();
        });
      });
      return;
    }
    const { main, grain } = pairs[idx++];
    traceSvgStrokeWithTool(
      gridTool,
      boardGridElement,
      main,
      grain ? [grain] : [],
      strokeDur,
      1,
      nextLine,
      { isFirst: idx === 1 },
    );
  };
  nextLine();
  return totalEst;
}

function animateStrikeWithMarker(winner, delayMs = 0, onDone = null) {
  const tools = activeTools();
  const toolName = winner === 1 ? tools.strikeX : tools.strikeO;
  const state = toolName ? TOOL_ACTORS[toolName] : null;
  if (!boardStrikeElement || prefersReducedMotion()) {
    boardStrikeElement?.classList.remove('is-drawing', 'is-tool-driven');
    strikeInFlight = false;
    scheduleAlpineMaskSync();
    onDone?.();
    return;
  }
  if (!toolName) {
    const allPaths = Array.from(boardStrikeElement.querySelectorAll('path'));
    const mainPath = boardStrikeElement.querySelector('.strike-stroke') || allPaths[0];
    if (!mainPath) {
      strikeInFlight = false;
      onDone?.();
      return;
    }
    const companions = allPaths.filter(p => p !== mainPath);
    boardStrikeElement.classList.add('is-drawing', 'is-tool-driven');
    for (const p of allPaths) p.style.strokeDashoffset = '106';
    strikeInFlight = true;
    const token = boardTransitionId;
    const run = () => {
      if (token !== boardTransitionId || !boardStrikeElement.contains(mainPath)) {
        strikeInFlight = false;
        onDone?.();
        return;
      }
      animateStrokeNoTool(mainPath, companions, 260, () => {
        if (token !== boardTransitionId) {
          strikeInFlight = false;
          return;
        }
        boardStrikeElement.classList.remove('is-drawing', 'is-tool-driven');
        strikeInFlight = false;
        scheduleAlpineMaskSync();
        onDone?.();
      }, token);
    };
    if (delayMs > 0) {
      strikeDrawTimeout = setTimeout(() => { strikeDrawTimeout = null; run(); }, delayMs);
    } else {
      run();
    }
    return;
  }
  if (!state?.actor) {
    boardStrikeElement?.classList.remove('is-drawing', 'is-tool-driven');
    strikeInFlight = false;
    onDone?.();
    return;
  }
  const allPaths = Array.from(boardStrikeElement.querySelectorAll('path'));
  const mainPath = boardStrikeElement.querySelector('.strike-stroke') || allPaths[0];
  if (!mainPath) {
    strikeInFlight = false;
    onDone?.();
    return;
  }
  const companions = allPaths.filter(p => p !== mainPath);
  boardStrikeElement.classList.add('is-drawing', 'is-tool-driven');
  for (const p of allPaths) p.style.strokeDashoffset = '106';
  strikeInFlight = true;
  const token = boardTransitionId;

  const startStroke = () => {
    if (token !== boardTransitionId || !boardStrikeElement.contains(mainPath)) {
      strikeInFlight = false;
      onDone?.();
      return;
    }
    traceSvgStrokeWithTool(
      toolName,
      boardStrikeElement,
      mainPath,
      companions,
      250,
      1,
      () => {
        if (token !== boardTransitionId) {
          strikeInFlight = false;
          return;
        }
        boardStrikeElement.classList.remove('is-drawing', 'is-tool-driven');
        returnToolToRest(toolName, 190, () => {
          if (token !== boardTransitionId) {
            strikeInFlight = false;
            return;
          }
          strikeInFlight = false;
          onDone?.();
        });
      },
      { isFirst: !state.active },
    );
  };

  const launch = () => {
    if (token !== boardTransitionId || !boardStrikeElement.contains(mainPath)) {
      strikeInFlight = false;
      onDone?.();
      return;
    }
    const activeOther = Object.values(TOOL_ACTORS).find(
      s => s.name !== toolName && (s.active || s.mode !== 'idle'),
    );
    if (activeOther) {
      returnToolToRest(activeOther.name, 160, () => {
        if (token !== boardTransitionId) {
          strikeInFlight = false;
          return;
        }
        scheduleHandoff(55, startStroke);
      });
      return;
    }
    startStroke();
  };

  if (delayMs > 0) {
    strikeDrawTimeout = setTimeout(() => {
      strikeDrawTimeout = null;
      launch();
    }, delayMs);
  } else {
    launch();
  }
}

function animateMarkWithMarker(prefix, svgEl, speedFactor = 1, options = {}) {
  const { keepHoverForStrike = false, onDone = null } = options;
  const tools = activeTools();
  const name = prefix === 'x' ? tools.x : tools.o;
  const state = name ? TOOL_ACTORS[name] : null;
  if (!svgEl || prefersReducedMotion()) {
    svgEl?.classList.remove('is-drawing', 'is-tool-driven');
    scheduleAlpineMaskSync();
    onDone?.();
    return;
  }
  if (!name) {
    const strokes = Array.from(svgEl.querySelectorAll('.mark-stroke'));
    const grains = Array.from(svgEl.querySelectorAll('.mark-grain'));
    if (!strokes.length) {
      svgEl.classList.remove('is-drawing', 'is-tool-driven');
      onDone?.();
      return;
    }
    svgEl.classList.add('is-tool-driven');
    for (const p of [...strokes, ...grains]) p.style.strokeDashoffset = '106';
    const token = boardTransitionId;
    let sIdx = 0;
    const nextStroke = () => {
      if (token !== boardTransitionId) return;
      if (!svgEl.isConnected || sIdx >= strokes.length) {
        svgEl.classList.remove('is-drawing', 'is-tool-driven');
        scheduleAlpineMaskSync();
        onDone?.();
        return;
      }
      const main = strokes[sIdx];
      const grain = grains[sIdx] ? [grains[sIdx]] : [];
      const dur = Math.max(75, Math.round((prefix === 'x' ? 128 : 220) * speedFactor));
      sIdx++;
      animateStrokeNoTool(main, grain, dur, nextStroke, token);
    };
    nextStroke();
    return;
  }
  if (!state?.actor) {
    svgEl?.classList.remove('is-drawing', 'is-tool-driven');
    onDone?.();
    return;
  }
  const strokes = Array.from(svgEl.querySelectorAll('.mark-stroke'));
  const grains = Array.from(svgEl.querySelectorAll('.mark-grain'));
  if (!strokes.length) {
    svgEl.classList.remove('is-drawing', 'is-tool-driven');
    onDone?.();
    return;
  }
  svgEl.classList.add('is-tool-driven');
  for (const p of [...strokes, ...grains]) p.style.strokeDashoffset = '106';

  const token = boardTransitionId;
  let sIdx = 0;
  const nextStroke = () => {
    if (token !== boardTransitionId) return;
    if (!svgEl.isConnected) {
      state.mode = 'idle';
      onDone?.();
      return;
    }
    if (sIdx >= strokes.length) {
      svgEl.classList.remove('is-drawing', 'is-tool-driven');
      if (keepHoverForStrike && state.pose) {
        const upPose = { ...state.pose, z: 0.58 };
        state.mode = 'hover';
        animatePoseTween(state, state.pose, upPose, 65, 0, () => {
          if (token !== boardTransitionId) return;
          state.mode = 'hover';
          onDone?.();
        });
      } else {
        returnToolToRest(name, Math.round(165 * speedFactor), () => {
          if (token !== boardTransitionId) return;
          onDone?.();
        });
      }
      return;
    }
    const main = strokes[sIdx];
    const grain = grains[sIdx] ? [grains[sIdx]] : [];
    const baseDur = prefix === 'x' ? 128 : 230;
    const dur = Math.max(65, Math.round(baseDur * speedFactor));
    sIdx++;
    traceSvgStrokeWithTool(name, svgEl, main, grain, dur, 1, nextStroke, { isFirst: sIdx === 1 && !state.active });
  };

  const activeOther = Object.values(TOOL_ACTORS).find(
    s => s.name !== name && (s.active || s.mode !== 'idle'),
  );
  if (activeOther) {
    if (mode === 'ai') {
      cancelActorAnim(activeOther.name, true);
      activeOther.mode = 'idle';
      activeOther.pose = null;
      setActorVisible(activeOther, false);
      nextStroke();
    } else {
      returnToolToRest(activeOther.name, 145, () => {
        if (token !== boardTransitionId) return;
        scheduleHandoff(35, nextStroke);
      });
    }
  } else {
    nextStroke();
  }
}

// Archetype decks (shuffled per game so adjacent symbols look genuinely distinct)
let xDeck = [];
let oDeck = [];
let xDeckCursor = 0;
let oDeckCursor = 0;

function randBetween(min, max) {
  return min + Math.random() * (max - min);
}

function shuffledIndices(count) {
  const arr = Array.from({length: count}, (_, i) => i);
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

function resetArchetypeDecks() {
  xDeck = shuffledIndices(X_ARCHETYPES.length);
  oDeck = shuffledIndices(O_ARCHETYPES.length);
  xDeckCursor = 0;
  oDeckCursor = 0;
}

function nextArchetypeIndex(prefix) {
  if (prefix === 'x') {
    if (xDeckCursor >= xDeck.length) {
      xDeck = shuffledIndices(X_ARCHETYPES.length);
      xDeckCursor = 0;
    }
    return xDeck[xDeckCursor++];
  }
  if (oDeckCursor >= oDeck.length) {
    oDeck = shuffledIndices(O_ARCHETYPES.length);
    oDeckCursor = 0;
  }
  return oDeck[oDeckCursor++];
}

function generateMarkSpec(prefix, boardSize = activeRules.boardSize) {
  const markStyle = activePreset().markStyle || 'marker';
  const isDigital = markStyle === 'digital';
  const archetypeIdx = nextArchetypeIndex(prefix);
  const tx = randBetween(-4.2, 4.2).toFixed(1);
  const ty = randBetween(-4.2, 4.2).toFixed(1);
  const deg = randBetween(-6.5, 6.5).toFixed(1);
  const sc = randBetween(0.87, 1.03).toFixed(3);
  const transform = `translate(${tx} ${ty}) rotate(${deg} 50 50) translate(50 50) scale(${sc}) translate(-50 -50)`;
  const sizeBoost = boardSize === 9 ? 0.9 : boardSize === 5 ? 0.35 : 0;

  let widthMin = 4.9;
  let widthMax = 5.9;
  let opMin = 0.88;
  let opMax = 0.96;
  let grainOpMin = 0.24;
  let grainOpMax = 0.32;
  if (isDigital) {
    widthMin = 5.1;
    widthMax = 5.1;
    opMin = 0.95;
    opMax = 0.95;
  } else if (markStyle === 'pen' || markStyle === 'fineliner') {
    widthMin = 4.2;
    widthMax = 4.9;
    opMin = 0.90;
    opMax = 0.97;
    grainOpMin = 0.14;
    grainOpMax = 0.20;
  } else if (markStyle === 'chalk') {
    widthMin = 5.5;
    widthMax = 6.4;
    opMin = 0.80;
    opMax = 0.90;
    grainOpMin = 0.32;
    grainOpMax = 0.42;
  } else if (markStyle === 'highlighter') {
    widthMin = 5.8;
    widthMax = 6.7;
    opMin = 0.82;
    opMax = 0.90;
    grainOpMin = 0.20;
    grainOpMax = 0.28;
  } else if (markStyle === 'frost') {
    widthMin = 9.4;
    widthMax = 11.2;
    opMin = 0.92;
    opMax = 0.96;
  }

  const strokeWidth = (randBetween(widthMin, widthMax) + sizeBoost).toFixed(1);
  const grainWidth = (randBetween(1.8, 2.2) + sizeBoost * 0.35).toFixed(1);
  const opacity = (opMin === opMax ? opMin : randBetween(opMin, opMax)).toFixed(2);
  const grainOpacity = randBetween(grainOpMin, grainOpMax).toFixed(2);
  const gdx = randBetween(-1.5, 1.5).toFixed(1);
  const gdy = randBetween(-1.4, 1.4).toFixed(1);
  const skipGrain = isDigital || markStyle === 'frost';

  if (prefix === 'x') {
    const [d1, d2] = X_ARCHETYPES[archetypeIdx];
    const strokeWidth2 = (randBetween(widthMin, widthMax) + sizeBoost).toFixed(1);
    const paths = [{cls: 'mark-stroke mark-stroke-1', d: d1, width: strokeWidth, opacity}];
    if (!skipGrain) {
      paths.push({cls: 'mark-grain mark-grain-1', d: d1, width: grainWidth, opacity: grainOpacity, grain: true});
    }
    paths.push({cls: 'mark-stroke mark-stroke-2', d: d2, width: strokeWidth2, opacity});
    if (!skipGrain) {
      paths.push({cls: 'mark-grain mark-grain-2', d: d2, width: grainWidth, opacity: grainOpacity, grain: true});
    }
    return {
      prefix: 'x',
      transform,
      grainTransform: `translate(${gdx} ${gdy})`,
      paths,
    };
  }

  const d = O_ARCHETYPES[archetypeIdx];
  const paths = [{cls: 'mark-stroke mark-stroke-1', d, width: strokeWidth, opacity}];
  if (!skipGrain) {
    paths.push({cls: 'mark-grain mark-grain-1', d, width: grainWidth, opacity: grainOpacity, grain: true});
  }
  return {
    prefix: 'o',
    transform,
    grainTransform: `translate(${gdx} ${gdy})`,
    paths,
  };
}

function buildMarkSvg(spec, isGhost, isDrawing) {
  const svg = document.createElementNS(SVG_NS, 'svg');
  const cls = isGhost
    ? 'cell-ghost'
    : `cell-mark mark-${spec.prefix}${isDrawing ? ' is-drawing' : ''}`;
  svg.setAttribute('class', cls);
  svg.setAttribute('viewBox', '0 0 100 100');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');

  const group = document.createElementNS(SVG_NS, 'g');
  group.setAttribute('transform', spec.transform);

  for (const p of spec.paths) {
    const path = document.createElementNS(SVG_NS, 'path');
    path.setAttribute('class', p.cls);
    path.setAttribute('pathLength', '100');
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('stroke-width', p.width);
    path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('stroke-linejoin', 'round');
    path.setAttribute('stroke-opacity', p.opacity);
    path.setAttribute('d', p.d);
    if (p.grain) path.setAttribute('transform', spec.grainTransform);
    group.appendChild(path);
  }

  svg.appendChild(group);
  return svg;
}

function renderHandDrawnGrid(size, animate = false, onDone = null) {
  if (!boardGridElement) return 0;
  if (gridDrawTimeout) {
    clearTimeout(gridDrawTimeout);
    gridDrawTimeout = null;
  }
  boardGridElement.classList.remove('is-drawing', 'is-tool-driven');
  boardGridElement.replaceChildren();

  const gridStyle = activePreset().gridStyle || 'pencil';
  const scale = 3 / size;
  const edgeMin = size === 3 ? 5 : size === 5 ? 3 : 2;
  const edgeMax = size === 3 ? 13 : size === 5 ? 7 : 4;
  const tiltAmp = size === 3 ? 2.8 : size === 5 ? 1.6 : 0.85;
  const bowAmp = size === 3 ? 2.7 : size === 5 ? 1.5 : 0.8;
  const widthMin = gridStyle === 'frost'
    ? (size === 3 ? 5.4 : size === 5 ? 3.8 : 2.6)
    : gridStyle === 'chalk'
      ? (size === 3 ? 2.8 : size === 5 ? 2.15 : 1.5)
      : (size === 3 ? 2.2 : size === 5 ? 1.7 : 1.15);
  const widthMax = gridStyle === 'frost'
    ? (size === 3 ? 6.8 : size === 5 ? 4.8 : 3.2)
    : gridStyle === 'chalk'
      ? (size === 3 ? 3.4 : size === 5 ? 2.6 : 1.85)
      : (size === 3 ? 2.8 : size === 5 ? 2.15 : 1.45);
  const opMin = gridStyle === 'frost' ? 0.80 : gridStyle === 'chalk' ? 0.72 : (size === 3 ? 0.68 : size === 5 ? 0.60 : 0.52);
  const opMax = gridStyle === 'frost' ? 0.90 : gridStyle === 'chalk' ? 0.84 : (size === 3 ? 0.78 : size === 5 ? 0.70 : 0.62);
  const showGrain = (gridStyle === 'pencil' || gridStyle === 'chalk') && size <= 5;
  const lineDur = size === 3 ? 160 : size === 5 ? 130 : 110;
  const lineStep = size === 3 ? 70 : size === 5 ? 30 : 16;
  let maxEndMs = 0;
  const pairs = [];

  const appendLine = (isVertical, pos, orderIdx) => {
    let d;
    let strokeWidth;
    let strokeOpacity;

    if (gridStyle === 'digital' || gridStyle === 'drafting') {
      const baseEdge = size === 3 ? 12 : size === 5 ? 8 : 5;
      const edge = gridStyle === 'drafting' ? Math.max(1, baseEdge - 4) : baseEdge;
      const endEdge = 300 - edge;
      d = isVertical
        ? `M ${pos.toFixed(1)} ${edge.toFixed(1)} L ${pos.toFixed(1)} ${endEdge.toFixed(1)}`
        : `M ${edge.toFixed(1)} ${pos.toFixed(1)} L ${endEdge.toFixed(1)} ${pos.toFixed(1)}`;
      strokeWidth = gridStyle === 'digital'
        ? (size === 3 ? 2.4 : size === 5 ? 1.8 : 1.3).toFixed(2)
        : (size === 3 ? 1.85 : size === 5 ? 1.45 : 1.05).toFixed(2);
      strokeOpacity = gridStyle === 'digital' ? '0.84' : '0.82';
    } else {
      const sEdge = randBetween(edgeMin, edgeMax);
      const eEdge = 300 - randBetween(edgeMin, edgeMax);
      const sShift = randBetween(-tiltAmp, tiltAmp);
      const eShift = randBetween(-tiltAmp, tiltAmp);
      const b1 = randBetween(-bowAmp, bowAmp);
      const b2 = randBetween(-bowAmp, bowAmp);

      const p0 = isVertical ? `${(pos + sShift).toFixed(1)} ${sEdge.toFixed(1)}` : `${sEdge.toFixed(1)} ${(pos + sShift).toFixed(1)}`;
      const c1 = isVertical
        ? `${(pos + sShift * 0.5 + b1).toFixed(1)} ${(sEdge + (eEdge - sEdge) * 0.33).toFixed(1)}`
        : `${(sEdge + (eEdge - sEdge) * 0.33).toFixed(1)} ${(pos + sShift * 0.5 + b1).toFixed(1)}`;
      const c2 = isVertical
        ? `${(pos + eShift * 0.5 + b2).toFixed(1)} ${(sEdge + (eEdge - sEdge) * 0.67).toFixed(1)}`
        : `${(sEdge + (eEdge - sEdge) * 0.67).toFixed(1)} ${(pos + eShift * 0.5 + b2).toFixed(1)}`;
      const p3 = isVertical ? `${(pos + eShift).toFixed(1)} ${eEdge.toFixed(1)}` : `${eEdge.toFixed(1)} ${(pos + eShift).toFixed(1)}`;
      d = `M ${p0} C ${c1}, ${c2}, ${p3}`;
      strokeWidth = randBetween(widthMin, widthMax).toFixed(2);
      strokeOpacity = randBetween(opMin, opMax).toFixed(2);
    }

    const delayMs = orderIdx * lineStep;
    maxEndMs = Math.max(maxEndMs, delayMs + lineDur);

    const main = document.createElementNS(SVG_NS, 'path');
    main.setAttribute('pathLength', '100');
    main.setAttribute('fill', 'none');
    main.setAttribute('stroke', 'currentColor');
    main.setAttribute('stroke-width', strokeWidth);
    main.setAttribute('stroke-linecap', 'round');
    main.setAttribute('stroke-opacity', strokeOpacity);
    main.setAttribute('d', d);
    main.style.setProperty('--line-dur', `${lineDur}ms`);
    main.style.setProperty('--line-delay', `${delayMs}ms`);
    boardGridElement.appendChild(main);

    let grain = null;
    if (showGrain) {
      const gOff = randBetween(0.8, 1.4) * scale;
      grain = document.createElementNS(SVG_NS, 'path');
      grain.setAttribute('pathLength', '100');
      grain.setAttribute('fill', 'none');
      grain.setAttribute('stroke', 'currentColor');
      grain.setAttribute('stroke-width', ((gridStyle === 'chalk' ? 1.35 : 1.05) * Math.max(0.65, scale)).toFixed(2));
      grain.setAttribute('stroke-linecap', 'round');
      grain.setAttribute('stroke-opacity', gridStyle === 'chalk' ? '0.30' : '0.22');
      grain.setAttribute('d', d);
      grain.setAttribute('transform', isVertical ? `translate(${gOff.toFixed(1)} 0)` : `translate(0 ${gOff.toFixed(1)})`);
      grain.style.setProperty('--line-dur', `${lineDur}ms`);
      grain.style.setProperty('--line-delay', `${delayMs + 14}ms`);
      boardGridElement.appendChild(grain);
    }
    pairs.push({ main, grain });
  };

  let order = 0;
  for (let i = 1; i < size; i++) {
    appendLine(true, (i / size) * 300, order++);
  }
  for (let i = 1; i < size; i++) {
    appendLine(false, (i / size) * 300, order++);
  }

  if (animate && !prefersReducedMotion()) {
    void boardGridElement.getBoundingClientRect();
    return animateGridWithPencil(size, pairs, onDone);
  }
  boardGridElement.classList.remove('is-drawing', 'is-tool-driven');
  gridTransitionActive = false;
  scheduleAlpineMaskSync();
  onDone?.();
  return 0;
}

/* ---------------- Translations, Selectors, Preferences ---------------- */

function t(key, params = {}) {
  let value = TRANSLATIONS[language]?.[key] || TRANSLATIONS.en[key] || key;
  for (const [name, replacement] of Object.entries(params)) {
    value = value.replaceAll(`{${name}}`, String(replacement));
  }
  return value;
}

function setStatus(key, params = {}) {
  statusState = {key, params};
  statusElement.textContent = t(key, params);
}

const agentName = id => t(`agent.${id}.name`);

function isAgentSupported(agentId, size) {
  if (size === 3) return true;
  if (size === 5) return ['random', 'rules', 'mcts', 'jev'].includes(agentId);
  return ['random', 'rules', 'jev'].includes(agentId);
}

function selectedRules() {
  return {
    boardSize: Number($('#board-size').value),
    winLength: Number($('#win-length').value),
  };
}

function populateBoardSizes() {
  const select = $('#board-size');
  select.innerHTML = '';
  for (const size of BOARD_SIZES) {
    select.add(new Option(`${size}×${size}`, String(size)));
  }
  select.value = '3';
}

function populateWinLengths(preferred) {
  const select = $('#win-length');
  const size = Number($('#board-size').value);
  select.innerHTML = '';
  for (let length = 3; length <= size; length++) {
    select.add(new Option(String(length), String(length)));
  }
  select.value = String(Math.min(size, Math.max(3, preferred)));
}

function populateAgentSelectors() {
  const {boardSize} = selectedRules();
  for (const id of ['human-agent', 'x-agent', 'o-agent']) {
    const select = $('#' + id);
    const previous = select.value || (id === 'human-agent' || id === 'o-agent' ? 'minimax' : 'rules');
    select.innerHTML = '';
    for (const agentId of AGENT_IDS) {
      const supported = isAgentSupported(agentId, boardSize);
      const option = new Option(agentName(agentId), agentId);
      option.disabled = !supported;
      if (!supported) {
        option.title = t(agentId === 'mcts' ? 'unavailableUnsupported' : 'unavailableOnly3x3');
      }
      select.add(option);
    }
    const matching = [...select.options].find(opt => opt.value === previous && !opt.disabled);
    const fallback = [...select.options].find(opt => !opt.disabled);
    if (matching) select.value = previous;
    else if (fallback) select.value = fallback.value;
  }
  renderAgentAvailability();
  updateSettingsSummary();
}

function renderAgentAvailability() {
  const {boardSize} = selectedRules();
  const details = $('#agent-availability');
  const list = $('#unavailable-agents');
  list.replaceChildren();
  for (const agentId of AGENT_IDS) {
    if (isAgentSupported(agentId, boardSize)) continue;
    const item = document.createElement('li');
    item.textContent = `${agentName(agentId)}: ${t(agentId === 'mcts' ? 'unavailableUnsupported' : 'unavailableOnly3x3')}`;
    list.appendChild(item);
  }
  details.classList.toggle('hidden', mode === 'local' || list.children.length === 0);
}

function setSeriesPopoverOpen(open) {
  const extra = $('#series-extra');
  if (extra) extra.classList.toggle('is-open', open);
  $('#series-extra-toggle')?.setAttribute('aria-expanded', String(open));
  $('#inline-series-toggle')?.setAttribute('aria-expanded', String(open));
}

function updateSettingsSummary() {
  const {boardSize, winLength} = selectedRules();
  if (!boardSize || !winLength) return;
  const base = t('settingsSummary', {size: boardSize, win: winLength});
  const summaryEl = $('#settings-summary');
  if (summaryEl) {
    if (mode === 'human') {
      const opp = $('#human-agent')?.value;
      summaryEl.textContent = opp ? `${base} · ${agentName(opp)}` : base;
    } else if (mode === 'ai') {
      const xA = $('#x-agent')?.value;
      const oA = $('#o-agent')?.value;
      const count = $('#series-count')?.value || '3';
      summaryEl.textContent = xA && oA ? `${base} · ${agentName(xA)} vs ${agentName(oA)} (${count}×)` : base;
    } else {
      summaryEl.textContent = `${base} · ${language === 'pl' ? '2 graczy' : '2 players'}`;
    }
  }
  const count = $('#series-count')?.value || '3';
  const seedVal = $('#seed')?.value.trim() || '';
  const seriesLabel = $('#series-extra-label');
  if (seriesLabel) {
    if (language === 'pl') {
      const noun = count === '1' ? 'partia' : 'partie';
      seriesLabel.textContent = `${count} ${noun} · ${seedVal ? `#${seedVal}` : 'losowe'}`;
    } else {
      const noun = count === '1' ? 'game' : 'games';
      seriesLabel.textContent = `${count} ${noun} · ${seedVal ? `#${seedVal}` : 'random'}`;
    }
  }
  const inlineLabel = $('.inline-series-label');
  if (inlineLabel) {
    inlineLabel.textContent = seedVal ? `${count}× #${seedVal} ▾` : `${count}× ▾`;
  }
}

function translateStaticContent() {
  document.querySelectorAll('[data-i18n]').forEach(element => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
    element.placeholder = t(element.dataset.i18nPlaceholder);
  });
  document.querySelectorAll('[data-i18n-aria]').forEach(element => {
    element.setAttribute('aria-label', t(element.dataset.i18nAria));
  });
  document.title = t('title');
  $('#meta-description').content = t('description');
  updateSceneStyleBar?.();
  renderPresetPopover?.();
}

function updatePreferenceControls() {
  document.documentElement.lang = language;
  document.documentElement.dataset.theme = theme;
  document.querySelectorAll('[data-language]').forEach(button => {
    const active = button.dataset.language === language;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
  });
  const button = $('#theme-toggle');
  const dark = theme === 'dark';
  const label = button.querySelector('[data-i18n]');
  button.setAttribute('aria-pressed', String(dark));
  button.setAttribute('aria-label', t(dark ? 'switchToLight' : 'switchToDark'));
  button.title = t(dark ? 'switchToLight' : 'switchToDark');
  label.dataset.i18n = dark ? 'lightTheme' : 'darkTheme';
  label.textContent = t(label.dataset.i18n);
  const iconUse = $('#theme-icon-use');
  if (iconUse) iconUse.setAttribute('href', dark ? '#ui-sun' : '#ui-moon');
  if (drawStampTextElement) drawStampTextElement.textContent = language === 'pl' ? 'REMIS' : 'DRAW';
  layoutScene3d();
}

function cancelBoardTransition() {
  boardTransitionId++;
  clearHandoffTimeout();
  if (aiTimeout) {
    clearTimeout(aiTimeout);
    aiTimeout = null;
  }
  if (eraseRafId !== null) {
    cancelAnimationFrame(eraseRafId);
    eraseRafId = null;
  }
  if (alpineBreathTimeout !== null) {
    clearTimeout(alpineBreathTimeout);
    alpineBreathTimeout = null;
  }
  if (alpineBreathEndTimeout !== null) {
    clearTimeout(alpineBreathEndTimeout);
    alpineBreathEndTimeout = null;
  }
  alpineBreathGroupEl?.classList.remove('is-breathing');
  boardInkLayerElement?.classList.remove('is-breath-fading');
  if (gridDrawTimeout) {
    clearTimeout(gridDrawTimeout);
    gridDrawTimeout = null;
  }
  if (initMarksTimeout) {
    clearTimeout(initMarksTimeout);
    initMarksTimeout = null;
  }
  if (strikeDrawTimeout) {
    clearTimeout(strikeDrawTimeout);
    strikeDrawTimeout = null;
  }
  gridTransitionActive = false;
  markAnimInFlight = false;
  strikeInFlight = false;
  pendingMove = null;
  if (eraseMaskPathElement) eraseMaskPathElement.style.strokeDashoffset = '100';
  boardStageElement?.classList.remove('is-erasing');
  boardGridElement?.classList.remove('is-drawing', 'is-tool-driven');
  if (boardStrikeElement) {
    boardStrikeElement.classList.remove('is-drawing', 'is-tool-driven');
    boardStrikeElement.querySelectorAll('path').forEach(p => { p.style.strokeDashoffset = '0'; });
  }
  cancelAllTools();
}

/* ---------------- Board Rendering & Winning Strike ---------------- */

function clearCellDrawTimer(cellState) {
  if (cellState?.drawTimeout) {
    clearTimeout(cellState.drawTimeout);
    cellState.drawTimeout = null;
  }
}

function clearStrikeAnimation() {
  if (strikeDrawTimeout) {
    clearTimeout(strikeDrawTimeout);
    strikeDrawTimeout = null;
  }
  strikeKey = null;
  if (boardStrikeElement) {
    boardStrikeElement.classList.remove('is-drawing', 'is-tool-driven', 'strike-x', 'strike-o', 'strike-draw');
    delete boardStrikeElement.dataset.instantStrike;
    boardStrikeElement.replaceChildren();
  }
}

function renderDrawState(animate = true) {
  if (!playPanelElement) return;
  if (!isDrawResult) {
    playPanelElement.classList.remove('is-draw');
    drawEmblemElement?.classList.add('hidden');
    if (drawStampElement) {
      drawStampElement.classList.add('hidden');
      drawStampElement.classList.remove('is-drawing');
    }
    if (drawArrowElement) {
      drawArrowElement.classList.add('hidden');
      drawArrowElement.classList.remove('is-drawing');
    }
    if (drawKey?.startsWith('board-equals:')) clearStrikeAnimation();
    drawKey = null;
    return;
  }

  playPanelElement.classList.add('is-draw');
  if (drawStampTextElement) drawStampTextElement.textContent = language === 'pl' ? 'REMIS' : 'DRAW';

  const nextKey = `${drawStyle}:${activeRules.boardSize}`;
  const changed = nextKey !== drawKey;
  if (drawKey?.startsWith('board-equals:') && drawStyle !== 'board-equals') {
    clearStrikeAnimation();
  }

  drawEmblemElement?.classList.toggle('hidden', drawStyle !== 'status-badge');

  if (drawArrowElement) {
    drawArrowElement.classList.toggle('hidden', drawStyle !== 'soft-arrow');
    if (drawStyle === 'soft-arrow' && animate && changed) {
      drawArrowElement.classList.remove('is-drawing');
      void drawArrowElement.getBoundingClientRect();
      drawArrowElement.classList.add('is-drawing');
    } else if (drawStyle !== 'soft-arrow') {
      drawArrowElement.classList.remove('is-drawing');
    }
  }

  if (drawStampElement) {
    drawStampElement.classList.toggle('hidden', drawStyle !== 'board-stamp');
    if (drawStyle === 'board-stamp' && animate && changed) {
      drawStampElement.classList.remove('is-drawing');
      void drawStampElement.getBoundingClientRect();
      drawStampElement.classList.add('is-drawing');
    } else if (drawStyle !== 'board-stamp') {
      drawStampElement.classList.remove('is-drawing');
    }
  }

  if (drawStyle === 'board-equals' && changed && boardStrikeElement) {
    clearStrikeAnimation();
    const bars = [
      {cls: 'draw-eq-1', y: 118, tilt: -2.2, bow: -3.4, width: 8.5, opacity: 0.78},
      {cls: 'draw-eq-1', y: 120.5, tilt: -1.8, bow: -2.2, width: 4.2, opacity: 0.28},
      {cls: 'draw-eq-2', y: 184, tilt: 1.8, bow: 3.0, width: 8.5, opacity: 0.78},
      {cls: 'draw-eq-2', y: 186.5, tilt: 2.1, bow: 2.0, width: 4.2, opacity: 0.28},
    ];
    for (const bar of bars) {
      const path = document.createElementNS(SVG_NS, 'path');
      path.setAttribute('class', bar.cls);
      path.setAttribute('pathLength', '100');
      path.setAttribute('fill', 'none');
      path.setAttribute('stroke', 'currentColor');
      path.setAttribute('stroke-width', String(bar.width));
      path.setAttribute('stroke-linecap', 'round');
      path.setAttribute('stroke-opacity', String(bar.opacity));
      path.setAttribute('d', `M 64 ${(bar.y + bar.tilt).toFixed(1)} Q 150 ${(bar.y + bar.bow).toFixed(1)} 236 ${(bar.y - bar.tilt).toFixed(1)}`);
      boardStrikeElement.appendChild(path);
    }
    boardStrikeElement.classList.add('strike-draw');
    if (animate) {
      void boardStrikeElement.getBoundingClientRect();
      boardStrikeElement.classList.add('is-drawing');
      strikeDrawTimeout = setTimeout(() => {
        strikeDrawTimeout = null;
        boardStrikeElement.classList.remove('is-drawing');
      }, 340);
    }
  }

  drawKey = nextKey;
}

function buildStrikeSpec(line, size, style) {
  const first = line[0];
  const last = line[line.length - 1];
  const x1 = ((first[1] + 0.5) / size) * 300;
  const y1 = ((first[0] + 0.5) / size) * 300;
  const x2 = ((last[1] + 0.5) / size) * 300;
  const y2 = ((last[0] + 0.5) / size) * 300;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len;
  const uy = dy / len;
  const px = -uy;
  const py = ux;
  const scale = 3 / size;
  const pt = (s, n) => `${(x1 + ux * s + px * n).toFixed(1)} ${(y1 + uy * s + py * n).toFixed(1)}`;
  const j = randBetween(-2.2, 2.2) * scale;

  const isDiagonal = first[0] !== last[0] && first[1] !== last[1];
  const sign = Math.random() < 0.5 ? 1 : -1;

  let ovRange = [0.33, 0.40];
  let sN = (randBetween(7.5, 11.0) * sign + j) * scale;
  let eN = (-randBetween(5.5, 8.5) * sign - j * 0.5) * scale;
  let bow = randBetween(-3.2, 3.2) * scale;
  let hw = size === 3 ? 13.6 : size === 5 ? 10.2 : 7.0;
  let w = size === 3 ? 6.2 : size === 5 ? 4.6 : 3.2;

  if (style === 'halo-offset') {
    ovRange = [0.36, 0.42];
    hw = size === 3 ? 13.8 : size === 5 ? 10.4 : 7.2;
    if (isDiagonal) {
      sN = (13.5 + j * 0.4) * sign * scale;
      eN = (13.5 - j * 0.4) * sign * scale;
      bow = randBetween(-2.2, 2.2) * scale;
    } else {
      sN = (7.5 + j * 0.6) * sign * scale;
      eN = (-6.0 - j * 0.5) * sign * scale;
    }
  } else if (style === 'halo-angle-long') {
    ovRange = [0.46, 0.52];
    hw = size === 3 ? 14.0 : size === 5 ? 10.5 : 7.2;
    w = size === 3 ? 6.3 : size === 5 ? 4.7 : 3.3;
    const span = (isDiagonal ? 18 : 12) * sign * scale;
    sN = span + j * 0.4 * scale;
    eN = -span - j * 0.4 * scale;
    bow = randBetween(-2.4, 2.4) * scale;
  } else if (style === 'halo-arc') {
    ovRange = [0.38, 0.44];
    hw = size === 3 ? 13.8 : size === 5 ? 10.4 : 7.2;
    w = size === 3 ? 6.3 : size === 5 ? 4.7 : 3.3;
    sN = (4 * sign + j * 0.4) * scale;
    eN = (4 * sign - j * 0.4) * scale;
    bow = (isDiagonal ? 17 : 11) * sign * scale;
  } else if (style === 'halo-combo') {
    ovRange = [0.44, 0.50];
    hw = size === 3 ? 14.2 : size === 5 ? 10.6 : 7.4;
    w = size === 3 ? 6.4 : size === 5 ? 4.8 : 3.4;
    if (isDiagonal) {
      sN = (15 * sign + j * 0.4) * scale;
      eN = (8 * sign - j * 0.4) * scale;
      bow = 3.5 * sign * scale;
    } else {
      sN = (7 * sign + j * 0.5) * scale;
      eN = (-5 * sign - j * 0.5) * scale;
      bow = randBetween(-2.8, 2.8) * scale;
    }
  }

  const ovStart = randBetween(ovRange[0], ovRange[1]) / size * 300;
  const ovEnd = randBetween(ovRange[0], ovRange[1]) / size * 300;
  const midN = (sN + eN) / 2 + bow;
  const mainD = `M ${pt(-ovStart, sN)} Q ${pt(len / 2, midN)} ${pt(len + ovEnd, eN)}`;
  const grainD = `M ${pt(-ovStart * 1.05, sN - 1.3 * scale)} Q ${pt(len / 2, midN + 1.2 * scale)} ${pt(len + ovEnd * 1.04, eN - 1.2 * scale)}`;

  const isDigital = activePreset().markStyle === 'digital';
  const isFrost = activePreset().markStyle === 'frost';
  if (isFrost) {
    hw = size === 3 ? 17.5 : size === 5 ? 13.0 : 9.0;
    w = size === 3 ? 9.6 : size === 5 ? 7.0 : 4.8;
  }
  const result = [
    {cls: 'strike-halo', d: mainD, width: hw, opacity: isFrost ? 0.55 : 0.97, linecap: 'round'},
    {cls: 'strike-stroke', d: mainD, width: w, opacity: isDigital ? 0.95 : 0.96, linecap: 'round'},
  ];
  if (!isDigital && !isFrost) {
    result.push({cls: 'strike-grain', d: grainD, width: w * 0.48, opacity: 0.24, linecap: 'round'});
  }
  return result;
}

function renderWinningStrike(animateStrike, instantStrike = false, deferToolAnim = false) {
  if (!boardStrikeElement) return;
  if (!winningLine || winningLine.length < 2) {
    if (strikeKey !== null) clearStrikeAnimation();
    return;
  }
  const size = activeRules.boardSize;
  const winner = board[winningLine[0][0]][winningLine[0][1]];
  if (!winner) return;
  const markStyle = activePreset().markStyle || 'marker';
  const nextKey = `${winStyle}:${markStyle}:${size}:${winner}:${winningLine.map(([r, c]) => `${r},${c}`).join(';')}`;
  if (nextKey === strikeKey) return;

  clearStrikeAnimation();
  strikeKey = nextKey;
  const paths = buildStrikeSpec(winningLine, size, winStyle);

  for (const spec of paths) {
    const path = document.createElementNS(SVG_NS, 'path');
    path.setAttribute('class', spec.cls);
    path.setAttribute('pathLength', '100');
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('stroke-width', spec.width.toFixed(1));
    path.setAttribute('stroke-linecap', spec.linecap);
    path.setAttribute('stroke-linejoin', 'round');
    path.setAttribute('stroke-opacity', String(spec.opacity));
    path.setAttribute('d', spec.d);
    if (animateStrike && deferToolAnim && !prefersReducedMotion()) {
      path.style.strokeDashoffset = '106';
    }
    boardStrikeElement.appendChild(path);
  }

  boardStrikeElement.classList.add(winner === 1 ? 'strike-x' : 'strike-o');

  if (animateStrike) {
    boardStrikeElement.dataset.instantStrike = String(instantStrike);
    void boardStrikeElement.getBoundingClientRect();
    if (deferToolAnim && !prefersReducedMotion()) {
      boardStrikeElement.classList.add('is-drawing', 'is-tool-driven');
    } else {
      animateStrikeWithMarker(winner, instantStrike ? 0 : 120);
    }
  }
}

function assignCellSpecs(cellState, size) {
  cellState.xSpec = generateMarkSpec('x', size);
  cellState.oSpec = generateMarkSpec('o', size);
  cellState.ghostMark = null;
}

function syncCellGhost(cellState, nextPrefix) {
  if (cellState.ghostMark === nextPrefix) return;
  cellState.ghostMark = nextPrefix;
  if (cellState.ghostSvg) {
    cellState.ghostSvg.remove();
    cellState.ghostSvg = null;
  }
  const spec = nextPrefix === 'x' ? cellState.xSpec : cellState.oSpec;
  const ghost = buildMarkSvg(spec, true, false);
  cellState.button.appendChild(ghost);
  cellState.ghostSvg = ghost;
}

function rebuildBoardGrid(size, animateGrid = false, onGridDone = null) {
  boardElement.innerHTML = '';
  for (const state of cellStates) clearCellDrawTimer(state);
  clearStrikeAnimation();
  resetArchetypeDecks();
  cellStates = [];
  renderedBoardSize = size;

  boardStageElement.dataset.boardSize = String(size);
  boardStageElement.style.setProperty('--board-size', size);
  boardStageElement.style.setProperty('--board-min-size', `min(100%, ${size * 26 + 2}px)`);
  renderHandDrawnGrid(size, animateGrid, onGridDone);

  for (let index = 0; index < size * size; index++) {
    const row = Math.floor(index / size);
    const column = index % size;
    const cell = document.createElement('button');
    cell.type = 'button';
    cell.className = 'cell';
    cell.dataset.index = String(index);
    cell.tabIndex = index === rovingCellIndex ? 0 : -1;

    const srMark = document.createElement('span');
    srMark.className = 'sr-only';
    srMark.setAttribute('aria-hidden', 'true');
    cell.appendChild(srMark);

    cell.onclick = () => play(row, column);
    cell.onpointerenter = () => {
      hoveredCellButton = cell;
      const activeMarker = getActiveTurnMarkerName();
      if (activeMarker) followMarkerHoverSmoothly(activeMarker);
    };
    cell.onpointerleave = () => {
      if (hoveredCellButton === cell) {
        hoveredCellButton = null;
        const activeMarker = getActiveTurnMarkerName();
        if (activeMarker) followMarkerHoverSmoothly(activeMarker);
      }
    };
    cell.onkeydown = event => {
      const deltas = {
        ArrowUp: [-1, 0],
        ArrowDown: [1, 0],
        ArrowLeft: [0, -1],
        ArrowRight: [0, 1],
      };
      const delta = deltas[event.key];
      if (!delta) return;
      event.preventDefault();
      const nextRow = Math.max(0, Math.min(size - 1, row + delta[0]));
      const nextColumn = Math.max(0, Math.min(size - 1, column + delta[1]));
      rovingCellIndex = nextRow * size + nextColumn;
      cell.tabIndex = -1;
      const nextCell = cellStates[rovingCellIndex].button;
      nextCell.tabIndex = 0;
      nextCell.focus();
    };

    const state = {
      button: cell,
      srMark,
      xSpec: null,
      oSpec: null,
      ghostMark: null,
      ghostSvg: null,
      svgElement: null,
      value: 0,
      drawTimeout: null,
    };
    assignCellSpecs(state, size);
    boardElement.appendChild(cell);
    cellStates.push(state);
  }
}

function render(animateNewMarks = true, animateStrike = animateNewMarks, instantStrike = false, animateToolMarks = animateNewMarks, onMarkDone = null) {
  const reducedMotion = prefersReducedMotion();
  const effectiveAnimateNew = animateNewMarks && !reducedMotion;
  const effectiveAnimateStrike = animateStrike && !reducedMotion;
  const effectiveAnimateTools = animateToolMarks && !reducedMotion;
  const size = activeRules.boardSize;
  const focusedCell = boardElement.contains(document.activeElement) ? document.activeElement : null;
  if (focusedCell?.dataset.index) rovingCellIndex = Number(focusedCell.dataset.index);
  rovingCellIndex = Math.min(rovingCellIndex, size * size - 1);

  if (renderedBoardSize !== size || cellStates.length !== size * size) {
    rebuildBoardGrid(size);
  }

  const nextMarkChar = currentPlayer === 1 ? 'X' : 'O';
  const nextPrefix = nextMarkChar.toLowerCase();
  const drawnMarks = [];

  for (let index = 0; index < size * size; index++) {
    const row = Math.floor(index / size);
    const column = index % size;
    const value = board[row][column];
    const cellState = cellStates[index];
    const cell = cellState.button;
    const blocked = busy || finished || value !== 0 || mode === 'ai'
      || (mode === 'human' && currentPlayer !== humanPlayer);
    const isWinningCell = Boolean(winningLine?.some(([lr, lc]) => lr === row && lc === column));

    cell.className = `cell ${value === 1 ? 'x' : value === -1 ? 'o' : ''}${isWinningCell ? ' winning' : ''}`;
    cell.tabIndex = index === rovingCellIndex ? 0 : -1;
    cell.setAttribute('aria-disabled', String(blocked));
    cell.ariaLabel = t(value === 0 ? 'cellEmpty' : isWinningCell ? 'cellWinning' : 'cellOccupied', {
      row: row + 1,
      column: column + 1,
      mark: value === 1 ? 'X' : 'O',
    });

    if (value !== cellState.value) {
      clearCellDrawTimer(cellState);
      if (cellState.svgElement) {
        cellState.svgElement.remove();
        cellState.svgElement = null;
      }
      cellState.value = value;

      if (value === 0) {
        cellState.srMark.textContent = '';
        assignCellSpecs(cellState, size);
      } else {
        const prefix = value === 1 ? 'x' : 'o';
        cellState.srMark.textContent = value === 1 ? 'X' : 'O';
        const spec = prefix === 'x' ? cellState.xSpec : cellState.oSpec;
        const svg = buildMarkSvg(spec, false, effectiveAnimateNew);
        cell.appendChild(svg);
        cellState.svgElement = svg;

        if (effectiveAnimateNew) {
          drawnMarks.push({ prefix, svg, cellState });
          if (!effectiveAnimateTools) {
            const duration = prefix === 'x' ? 355 : 310;
            cellState.drawTimeout = setTimeout(() => {
              cellState.drawTimeout = null;
              if (cellState.svgElement) cellState.svgElement.classList.remove('is-drawing');
            }, duration);
          }
        }
      }
    }

    if (!blocked && value === 0) {
      cell.dataset.nextMark = nextMarkChar;
      syncCellGhost(cellState, nextPrefix);
    } else {
      delete cell.dataset.nextMark;
    }
  }

  const deferToolAnim = Boolean(
    effectiveAnimateTools
    && drawnMarks.length > 0
    && winningLine
    && winningLine.length >= 2
  );

  playPanelElement?.classList.toggle('is-win', Boolean(winningLine));
  renderWinningStrike(effectiveAnimateStrike, instantStrike, deferToolAnim);
  renderDrawState(effectiveAnimateStrike || (instantStrike && !reducedMotion));

  if (effectiveAnimateTools && drawnMarks.length > 0) {
    const speedFactor = mode === 'ai' ? Math.max(0.55, Math.min(1, Number($('#speed')?.value || 500) / 500)) : 1;
    const winner = deferToolAnim ? board[winningLine[0][0]][winningLine[0][1]] : 0;
    for (let i = 0; i < drawnMarks.length - 1; i++) {
      const prior = drawnMarks[i];
      const duration = prior.prefix === 'x' ? 355 : 310;
      prior.cellState.drawTimeout = setTimeout(() => {
        prior.cellState.drawTimeout = null;
        if (prior.cellState.svgElement) prior.cellState.svgElement.classList.remove('is-drawing');
      }, duration);
    }
    const finalItem = drawnMarks[drawnMarks.length - 1];
    animateMarkWithMarker(finalItem.prefix, finalItem.svg, speedFactor, {
      keepHoverForStrike: deferToolAnim && Boolean(winner),
      onDone: () => {
        if (deferToolAnim && winner) {
          animateStrikeWithMarker(winner, 80, () => {
            if (onMarkDone) onMarkDone();
            else syncTurnMarkerHover();
          });
        } else {
          if (onMarkDone) onMarkDone();
          else syncTurnMarkerHover();
        }
      },
    });
  } else {
    if (onMarkDone) onMarkDone();
    else syncTurnMarkerHover();
  }

  if (focusedCell && cellStates[rovingCellIndex]) {
    cellStates[rovingCellIndex].button.focus({preventScroll: true});
  }
  scheduleAlpineMaskSync();

  let note;
  if (mode === 'ai') note = t('playsAs', {x: agentName($('#x-agent').value), o: agentName($('#o-agent').value)});
  else if (mode === 'local') note = t('twoPlayers');
  else note = t(`agent.${$('#human-agent').value}.description`);

  const available = AGENT_IDS.filter(id => isAgentSupported(id, size)).map(agentName);
  if (mode !== 'local' && available.length > 0 && available.length < AGENT_IDS.length) {
    note += ` ${t('availableAgents', {agents: available.join(', ')})}`;
  }
  const noteHeading = $('#note-heading');
  if (noteHeading) {
    if (mode === 'human') noteHeading.textContent = agentName($('#human-agent').value);
    else if (mode === 'ai') noteHeading.textContent = language === 'pl' ? 'Skład serii' : 'Series matchup';
    else noteHeading.textContent = language === 'pl' ? 'Gra lokalna · X vs O' : 'Local match · X vs O';
  }
  noteElement.textContent = note;
  playPanelElement?.classList.toggle('is-ai-mode', mode === 'ai');
  playPanelElement?.classList.toggle('is-local-mode', mode === 'local');
  playPanelElement?.classList.toggle('is-human-mode', mode === 'human');
  updateSettingsSummary();
}

/* ---------------- Local Playable Game Engine ---------------- */

function evaluateBoard(position = board, rules = activeRules) {
  const directions = [[0, 1], [1, 0], [1, 1], [1, -1]];
  for (let row = 0; row < rules.boardSize; row++) {
    for (let column = 0; column < rules.boardSize; column++) {
      const player = position[row][column];
      if (!player) continue;
      for (const [rd, cd] of directions) {
        const segment = [];
        for (let offset = 0; offset < rules.winLength; offset++) {
          const nr = row + offset * rd;
          const nc = column + offset * cd;
          if (nr < 0 || nr >= rules.boardSize || nc < 0 || nc >= rules.boardSize) break;
          if (position[nr][nc] !== player) break;
          segment.push([nr, nc]);
        }
        if (segment.length === rules.winLength) return {winner: player, line: segment};
      }
    }
  }
  return {winner: position.flat().every(Boolean) ? 0 : null, line: null};
}

function legalMoves(position, size) {
  const moves = [];
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      if (position[r][c] === 0) moves.push([r, c]);
    }
  }
  return moves;
}

function findImmediateWinningMove(position, rules, player) {
  const moves = legalMoves(position, rules.boardSize);
  for (const [r, c] of moves) {
    position[r][c] = player;
    const win = evaluateBoard(position, rules).winner === player;
    position[r][c] = 0;
    if (win) return [r, c];
  }
  return null;
}

function minimax3x3(position, player, depth, alpha, beta, rng) {
  const check = evaluateBoard(position, {boardSize: 3, winLength: 3});
  if (check.winner !== null) {
    return {score: check.winner === 0 ? 0 : check.winner * (10 - depth), move: null};
  }
  const moves = legalMoves(position, 3);
  let bestScore = player === 1 ? -Infinity : Infinity;
  let bestMoves = [];
  for (const [r, c] of moves) {
    position[r][c] = player;
    const {score} = minimax3x3(position, -player, depth + 1, alpha, beta, rng);
    position[r][c] = 0;
    if (player === 1) {
      if (score > bestScore) {
        bestScore = score;
        bestMoves = [[r, c]];
      } else if (score === bestScore) {
        bestMoves.push([r, c]);
      }
      alpha = Math.max(alpha, bestScore);
    } else {
      if (score < bestScore) {
        bestScore = score;
        bestMoves = [[r, c]];
      } else if (score === bestScore) {
        bestMoves.push([r, c]);
      }
      beta = Math.min(beta, bestScore);
    }
    if (beta < alpha) break;
  }
  const choice = bestMoves[Math.floor(rng() * bestMoves.length)];
  return {score: bestScore, move: choice};
}

function pickAiMove(position, rules, player, algorithm, rng = Math.random) {
  const moves = legalMoves(position, rules.boardSize);
  if (!moves.length) return null;
  if (algorithm === 'random') {
    return moves[Math.floor(rng() * moves.length)];
  }
  if (rules.boardSize === 3 && ['minimax', 'q_learning', 'dqn', 'imitation', 'reinforce'].includes(algorithm)) {
    const clone = position.map(row => row.slice());
    return minimax3x3(clone, player, 0, -Infinity, Infinity, rng).move;
  }
  const winNow = findImmediateWinningMove(position, rules, player);
  if (winNow) return winNow;
  const blockNow = findImmediateWinningMove(position, rules, -player);
  if (blockNow) return blockNow;

  const mid = Math.floor(rules.boardSize / 2);
  if (position[mid][mid] === 0 && rng() < 0.7) return [mid, mid];

  const scored = moves.map(([r, c]) => {
    let neighborScore = 0;
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        if (dr === 0 && dc === 0) continue;
        const nr = r + dr;
        const nc = c + dc;
        if (nr >= 0 && nr < rules.boardSize && nc >= 0 && nc < rules.boardSize && position[nr][nc] !== 0) {
          neighborScore += position[nr][nc] === player ? 2 : 1;
        }
      }
    }
    return {move: [r, c], weight: neighborScore + rng() * 0.8};
  });
  scored.sort((a, b) => b.weight - a.weight);
  return scored[0].move;
}

function finish(onDone = null) {
  const res = evaluateBoard();
  if (res.winner === null) return false;
  finished = true;
  winningLine = res.line;
  isDrawResult = res.winner === 0;
  pendingMove = null;
  if (res.winner === 0) setStatus('draw');
  else if (mode === 'local') setStatus('playerWins', {player: res.winner === 1 ? 'X' : 'O'});
  else setStatus(res.winner === humanPlayer ? 'youWin' : 'aiWins');
  render(true, true, false, true, onDone);
  return true;
}

function flushPendingMove() {
  if (
    !pendingMove
    || finished
    || busy
    || markAnimInFlight
    || gridTransitionActive
    || strikeInFlight
    || mode === 'ai'
  ) {
    return false;
  }
  if (mode === 'human' && currentPlayer !== humanPlayer) return false;
  const next = pendingMove;
  pendingMove = null;
  if (board[next.row]?.[next.column] !== 0) return false;
  play(next.row, next.column);
  return true;
}

function play(row, column) {
  if (
    finished
    || mode === 'ai'
    || gridTransitionActive
    || strikeInFlight
    || boardStageElement?.classList.contains('is-erasing')
    || board[row]?.[column] !== 0
  ) {
    return;
  }
  if (busy || markAnimInFlight || (mode === 'human' && currentPlayer !== humanPlayer)) {
    pendingMove = { row, column };
    return;
  }
  pendingMove = null;
  clearHandoffTimeout();
  markAnimInFlight = true;
  board[row][column] = currentPlayer;
  currentPlayer *= -1;
  if (finish(() => {
    markAnimInFlight = false;
    syncTurnMarkerHover();
  })) {
    return;
  }
  if (mode === 'local') {
    setStatus('playerTurn', {player: currentPlayer === 1 ? 'X' : 'O'});
    render(true, false, false, true, () => {
      const pauseMs = pendingMove ? 35 : 70;
      scheduleHandoff(pauseMs, () => {
        markAnimInFlight = false;
        if (!flushPendingMove()) syncTurnMarkerHover();
      });
    });
  } else {
    busy = true;
    setStatus('aiThinking');
    render(true, false, false, true, () => {
      scheduleHandoff(70, () => {
        markAnimInFlight = false;
        scheduleAiMove(220);
      });
    });
  }
}

function scheduleAiMove(delayMs = 280) {
  if (aiTimeout) clearTimeout(aiTimeout);
  busy = true;
  setStatus('aiThinking');
  render(false, false, false, false);
  aiTimeout = setTimeout(() => {
    aiTimeout = null;
    if (mode !== 'human' || finished) {
      busy = false;
      render(false, false, false, false);
      return;
    }
    const move = pickAiMove(board, activeRules, currentPlayer, $('#human-agent').value);
    if (move) {
      board[move[0]][move[1]] = currentPlayer;
      currentPlayer *= -1;
    }
    markAnimInFlight = true;
    if (finish(() => {
      busy = false;
      markAnimInFlight = false;
      syncTurnMarkerHover();
    })) {
      return;
    }
    setStatus('yourTurn', {player: currentPlayer === 1 ? 'X' : 'O'});
    render(true, false, false, true, () => {
      const pauseMs = pendingMove ? 35 : 70;
      scheduleHandoff(pauseMs, () => {
        busy = false;
        markAnimInFlight = false;
        if (!flushPendingMove()) render(false, false, false, false);
      });
    });
  }, delayMs);
}

function resetBoard(animate = false, redrawGrid = true, animateGrid = false) {
  if (aiTimeout) {
    clearTimeout(aiTimeout);
    aiTimeout = null;
  }
  activeRules = selectedRules();
  board = Array.from({length: activeRules.boardSize}, () => Array(activeRules.boardSize).fill(0));
  currentPlayer = 1;
  busy = false;
  finished = false;
  winningLine = null;
  isDrawResult = false;
  drawKey = null;
  rovingCellIndex = 0;
  if (redrawGrid && renderedBoardSize === activeRules.boardSize) {
    resetArchetypeDecks();
    renderHandDrawnGrid(activeRules.boardSize, animateGrid);
  }
  render(animate);
}

function buildScrubStrokes(maskWidth, angleDeg, stepFactor = 0.84, over = 0.02) {
  const rad = (angleDeg * Math.PI) / 180;
  const ux = Math.cos(rad);
  const uy = Math.sin(rad);
  const vx = -uy;
  const vy = ux;
  const H = 0.52;
  const corners = [[-H, -H], [H, -H], [H, H], [-H, H]];
  const us = corners.map(([cx, cy]) => cx * ux + cy * uy);
  const uMin = Math.min(...us);
  const uMax = Math.max(...us);

  const vBounds = uVal => {
    let lo = -2;
    let hi = 2;
    for (const [a, b] of [[ux, vx], [uy, vy]]) {
      if (Math.abs(b) < 1e-6) continue;
      const v1 = (-H - uVal * a) / b;
      const v2 = (H - uVal * a) / b;
      lo = Math.max(lo, Math.min(v1, v2));
      hi = Math.min(hi, Math.max(v1, v2));
    }
    return lo <= hi ? [lo, hi] : [-0.06, 0.06];
  };

  const uStart = uMin + maskWidth * 0.32;
  const uEnd = uMax - maskWidth * 0.32;
  const nPasses = Math.max(4, Math.ceil((uEnd - uStart) / (maskWidth * stepFactor)) + 1);
  let side = Math.random() < 0.5 ? -1 : 1;
  const strokes = [];
  let prevEnd = null;

  for (let i = 0; i < nPasses; i++) {
    const uBase = uStart + (uEnd - uStart) * (i / (nPasses - 1));
    const tilt = randBetween(-maskWidth * 0.06, maskWidth * 0.06);
    const u0 = uBase - tilt * 0.5;
    const u1 = uBase + tilt * 0.5;
    const [lo1, hi1] = vBounds(Math.max(uMin + 0.01, Math.min(uMax - 0.01, uBase)));
    const [lo2, hi2] = vBounds(Math.max(uMin + 0.01, Math.min(uMax - 0.01, uBase - maskWidth * 0.25)));
    const [lo3, hi3] = vBounds(Math.max(uMin + 0.01, Math.min(uMax - 0.01, uBase + maskWidth * 0.25)));
    const loEff = Math.min(lo1, lo2, lo3);
    const hiEff = Math.max(hi1, hi2, hi3);
    const pad0 = over + randBetween(0, 0.015);
    const pad1 = over + randBetween(0, 0.015);
    const v0 = side < 0 ? loEff - pad0 : hiEff + pad0;
    const v1 = side < 0 ? hiEff + pad1 : loEff - pad1;
    const p0 = [0.5 + u0 * ux + v0 * vx, 0.5 + u0 * uy + v0 * vy];
    const p1 = [0.5 + u1 * ux + v1 * vx, 0.5 + u1 * uy + v1 * vy];

    if (prevEnd) {
      strokes.push({
        a: prevEnd,
        c: [(prevEnd[0] + p0[0]) / 2, (prevEnd[1] + p0[1]) / 2],
        b: p0,
        connector: true,
      });
    }

    const mx = (p0[0] + p1[0]) / 2;
    const my = (p0[1] + p1[1]) / 2;
    const dx = p1[0] - p0[0];
    const dy = p1[1] - p0[1];
    const len = Math.hypot(dx, dy) || 1;
    const bow = randBetween(-0.016, 0.016) * Math.min(1, len);
    strokes.push({a: p0, c: [mx + (-dy / len) * bow, my + (dx / len) * bow], b: p1, connector: false});
    prevEnd = p1;
    side *= -1;
  }
  return strokes;
}

function buildErasePlan(pattern, eraserStyle) {
  let maskWidth = 0.146;
  if (eraserStyle === 'pencil-tip') maskWidth = 0.133;
  else if (eraserStyle === 'stylus-wipe') maskWidth = 0.175;
  else if (eraserStyle === 'chalk-sponge') maskWidth = 0.185;
  else if (eraserStyle === 'white-block' || eraserStyle === 'school-classic') maskWidth = 0.146;
  let strokes;
  let continuous = false;

  if (pattern === 'horiz-scrub') {
    strokes = buildScrubStrokes(maskWidth, 90 + randBetween(-5, 5), 0.84, 0.02);
  } else if (pattern === 'cross-hatch') {
    const a1 = 45 + randBetween(-7, 7);
    const a2 = a1 + 90 + randBetween(-5, 5);
    const s1 = buildScrubStrokes(maskWidth * 2.1, a1, 0.92, 0.01);
    const s2 = buildScrubStrokes(maskWidth, a2, 0.84, 0.02);
    const pEnd = s1[s1.length - 1].b;
    const pStart = s2[0].a;
    const mid = [(pEnd[0] + pStart[0]) / 2 + randBetween(-0.02, 0.02), (pEnd[1] + pStart[1]) / 2 + randBetween(-0.02, 0.02)];
    strokes = [...s1, {a: pEnd, c: mid, b: pStart, connector: true}, ...s2];
  } else if (pattern === 'spiral-scrub') {
    continuous = true;
    const rMax = 0.84;
    const dr = maskWidth * 0.76;
    const turns = rMax / dr;
    const nSegs = Math.max(22, Math.round(turns * 8));
    const startA = randBetween(0, Math.PI * 2);
    const dir = Math.random() < 0.5 ? -1 : 1;
    const pts = [];
    for (let k = 0; k <= nSegs; k++) {
      const t = k / nSegs;
      const ang = startA + dir * t * turns * Math.PI * 2;
      const rad = t * rMax + (k > 0 && k < nSegs ? randBetween(-0.006, 0.006) : 0);
      pts.push([0.5 + rad * Math.cos(ang), 0.5 + rad * Math.sin(ang)]);
    }
    strokes = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      const mx = (a[0] + b[0]) / 2;
      const my = (a[1] + b[1]) / 2;
      const ox = mx - 0.5;
      const oy = my - 0.5;
      const ol = Math.hypot(ox, oy) || 1;
      strokes.push({a, c: [mx + (ox / ol) * 0.008, my + (oy / ol) * 0.008], b, connector: false});
    }
  } else {
    const baseAngle = (Math.random() < 0.5 ? 45 : 135) + randBetween(-7, 7);
    strokes = buildScrubStrokes(maskWidth, baseAngle, 0.84, 0.02);
  }

  const lengths = strokes.map(({a, c, b}) => {
    let acc = 0;
    let px = a[0];
    let py = a[1];
    for (let i = 1; i <= 8; i++) {
      const t = i / 8;
      const mt = 1 - t;
      const x = mt * mt * a[0] + 2 * mt * t * c[0] + t * t * b[0];
      const y = mt * mt * a[1] + 2 * mt * t * c[1] + t * t * b[1];
      acc += Math.hypot(x - px, y - py);
      px = x;
      py = y;
    }
    return acc;
  });

  const totalLen = lengths.reduce((sum, v) => sum + v, 0) || 1;
  const sBreaks = [0];
  let sAcc = 0;
  for (const len of lengths) {
    sAcc += len;
    sBreaks.push(sAcc / totalLen);
  }
  sBreaks[sBreaks.length - 1] = 1;

  const tWeights = strokes.map((s, idx) => {
    const len = lengths[idx];
    if (continuous) return len;
    return s.connector ? len * 0.65 : Math.sqrt(len);
  });
  const totalTW = tWeights.reduce((sum, v) => sum + v, 0) || 1;
  const tBreaks = [0];
  let tAcc = 0;
  for (const w of tWeights) {
    tAcc += w;
    tBreaks.push(tAcc / totalTW);
  }
  tBreaks[tBreaks.length - 1] = 1;

  const first = strokes[0].a;
  const maskD = `M ${first[0].toFixed(3)} ${first[1].toFixed(3)} `
    + strokes.map(({c, b}) => `Q ${c[0].toFixed(3)} ${c[1].toFixed(3)} ${b[0].toFixed(3)} ${b[1].toFixed(3)}`).join(' ');
  const guideD = `M ${(first[0] * 300).toFixed(1)} ${(first[1] * 300).toFixed(1)} `
    + strokes.map(({c, b}) => `Q ${(c[0] * 300).toFixed(1)} ${(c[1] * 300).toFixed(1)} ${(b[0] * 300).toFixed(1)} ${(b[1] * 300).toFixed(1)}`).join(' ');

  return {maskWidth, maskD, guideD, sBreaks, tBreaks, continuous, pattern};
}

function startNewGameWithErase(onReady) {
  cancelBoardTransition();
  const preset = activePreset();
  const eraseTool = preset.tools.erase;
  const activeErasePattern = preset.erasePattern || erasePattern;
  const activeEraserStyle = preset.eraserStyle || document.documentElement.dataset.eraserStyle || 'school-classic';
  const reducedMotion = prefersReducedMotion();

  if (activeEraserStyle === 'breath-fog') {
    if (reducedMotion || renderedBoardSize <= 0) {
      resetBoard(false, true, false);
      scheduleAlpineMaskSync();
      onReady();
      return;
    }
    const token = ++boardTransitionId;
    busy = true;
    finished = true;
    gridTransitionActive = true;
    isDrawResult = false;
    drawKey = null;
    playPanelElement?.classList.remove('is-draw', 'is-win');
    drawEmblemElement?.classList.add('hidden');
    drawStampElement?.classList.add('hidden');
    drawStampElement?.classList.remove('is-drawing');
    drawArrowElement?.classList.add('hidden');
    drawArrowElement?.classList.remove('is-drawing');

    if (alpineBreathGroupEl) {
      alpineBreathGroupEl.classList.remove('is-breathing');
      void alpineBreathGroupEl.offsetWidth;
      alpineBreathGroupEl.classList.add('is-breathing');
    }
    boardInkLayerElement?.classList.add('is-breath-fading');

    alpineBreathTimeout = setTimeout(() => {
      alpineBreathTimeout = null;
      if (token !== boardTransitionId) return;
      activeRules = selectedRules();
      board = Array.from({length: activeRules.boardSize}, () => Array(activeRules.boardSize).fill(0));
      currentPlayer = 1;
      winningLine = null;
      rovingCellIndex = 0;
      clearStrikeAnimation();
      boardGridElement?.replaceChildren();
      for (const state of cellStates) {
        clearCellDrawTimer(state);
        if (state.svgElement) {
          state.svgElement.remove();
          state.svgElement = null;
        }
        state.srMark.textContent = '';
        state.value = 0;
        delete state.button.dataset.nextMark;
        state.button.className = 'cell';
        state.button.setAttribute('aria-disabled', 'true');
      }
      renderDrawState(false);
      if (alpineMaskStrokesEl) alpineMaskStrokesEl.replaceChildren();
      boardInkLayerElement?.classList.remove('is-breath-fading');
      resetArchetypeDecks();
      const onGridDone = () => {
        if (token !== boardTransitionId) return;
        busy = false;
        finished = false;
        scheduleAlpineMaskSync();
        onReady();
      };
      if (renderedBoardSize !== activeRules.boardSize || cellStates.length !== activeRules.boardSize * activeRules.boardSize) {
        rebuildBoardGrid(activeRules.boardSize, true, onGridDone);
      } else {
        renderHandDrawnGrid(activeRules.boardSize, true, onGridDone);
      }
      alpineBreathEndTimeout = setTimeout(() => {
        alpineBreathEndTimeout = null;
        alpineBreathGroupEl?.classList.remove('is-breathing');
      }, 640);
    }, 340);
    return;
  }

  const eraserState = eraseTool ? TOOL_ACTORS[eraseTool] : null;
  const eraserSvg = eraserGuidePathElement?.ownerSVGElement;
  if (renderedBoardSize <= 0 || reducedMotion || !eraseMaskPathElement || !eraserGuidePathElement || !eraserSvg || !eraserState?.actor) {
    resetBoard(false, true, true);
    onReady();
    return;
  }

  const token = ++boardTransitionId;
  busy = true;
  finished = true;
  gridTransitionActive = true;
  isDrawResult = false;
  drawKey = null;

  // Hide status-only draw decorations immediately, leaving any board-equals strokes in #board-ink-layer to be wiped off
  playPanelElement?.classList.remove('is-draw');
  drawEmblemElement?.classList.add('hidden');
  drawStampElement?.classList.add('hidden');
  drawStampElement?.classList.remove('is-drawing');
  drawArrowElement?.classList.add('hidden');
  drawArrowElement?.classList.remove('is-drawing');

  const plan = buildErasePlan(activeErasePattern, activeEraserStyle);

  eraseMaskPathElement.setAttribute('d', plan.maskD);
  eraseMaskPathElement.setAttribute('stroke-width', plan.maskWidth.toFixed(3));
  eraserGuidePathElement.setAttribute('d', plan.guideD);
  eraseMaskPathElement.style.strokeDashoffset = '100';
  boardStageElement.classList.add('is-erasing');

  const durationMs = preset.id === 'tablet-desk' ? Math.min(eraserDurationMs, 750) : eraserDurationMs;
  const totalLen = eraserGuidePathElement.getTotalLength();
  const p0 = eraserGuidePathElement.getPointAtLength(0);
  const startScreen = getScreenPoint(eraserSvg, p0.x, p0.y) || { x: window.innerWidth * 0.5, y: window.innerHeight * 0.5 };
  const eraserRest = getRestingPose(eraseTool);
  const scale = getPropScale();
  const eraseTailLen = getPencilEraserTailLen(eraseTool);
  const useTailEnd = eraseTailLen > 0;
  const isSponge = activeEraserStyle === 'chalk-sponge';
  const baseEraseAngle = isSponge ? 0 : 34;
  const entryTarget = useTailEnd
    ? makeTailContactPose(startScreen.x, startScreen.y, 180 + 34, 0.04, scale, eraseTailLen)
    : { x: startScreen.x, y: startScreen.y, angle: baseEraseAngle, z: 0.04, scale };
  const entryMs = useTailEnd ? 170 : 120;
  const entryArc = useTailEnd ? 0.62 : 0.55;

  animatePoseTween(eraserState, eraserRest, entryTarget, entryMs, entryArc, ok => {
    if (!ok || token !== boardTransitionId) return;
    eraserState.mode = 'erasing';
    const startTime = performance.now();
    let currentAngle = baseEraseAngle;

    const step = now => {
      if (token !== boardTransitionId) {
        eraseRafId = null;
        return;
      }
      const raw = Math.min(1, (now - startTime) / durationMs);
      let progress;
      let speedFactor = 0;
      let scrubPhase = 0;
      let dir = 1;

      if (plan.continuous) {
        const eased = raw < 0.5 ? 2 * raw * raw : 1 - Math.pow(-2 * raw + 2, 2) / 2;
        progress = 0.7 * raw + 0.3 * eased;
        speedFactor = Math.sin(Math.min(1, raw) * Math.PI);
      } else {
        let idx = 0;
        while (idx < plan.tBreaks.length - 2 && raw > plan.tBreaks[idx + 1]) idx++;
        const t0 = plan.tBreaks[idx];
        const t1 = plan.tBreaks[idx + 1];
        const localT = t1 > t0 ? Math.max(0, Math.min(1, (raw - t0) / (t1 - t0))) : 1;
        const easedLocal = 0.5 - 0.5 * Math.cos(Math.PI * localT);
        speedFactor = Math.sin(Math.PI * localT);
        scrubPhase = localT;
        dir = idx % 2 === 0 ? 1 : -1;
        progress = plan.sBreaks[idx] + easedLocal * (plan.sBreaks[idx + 1] - plan.sBreaks[idx]);
      }

      eraseMaskPathElement.style.strokeDashoffset = (100 * (1 - progress)).toFixed(2);
      const dist = progress * totalLen;
      const pt = eraserGuidePathElement.getPointAtLength(dist);
      const ptNext = eraserGuidePathElement.getPointAtLength(Math.min(totalLen, dist + 4));
      const dx = ptNext.x - pt.x;
      const dy = ptNext.y - pt.y;
      const mag = Math.hypot(dx, dy) || 1;
      const nx = -dy / mag;
      const ny = dx / mag;
      const jitter = plan.continuous ? 0 : Math.sin(scrubPhase * Math.PI * 3) * 0.9;
      const xPos = pt.x + nx * jitter;
      const yPos = pt.y + ny * jitter;

      const targetAngle = isSponge
        ? Math.sin(raw * Math.PI * 6) * 5 * (plan.continuous ? 1 : speedFactor)
        : plan.continuous
          ? 34 + Math.sin(raw * Math.PI * 6) * 9
          : (plan.pattern === 'horiz-scrub' ? 42 : 34) + dir * 9 * speedFactor;
      currentAngle = currentAngle + (targetAngle - currentAngle) * 0.35;

      const scr = getScreenPoint(eraserSvg, xPos, yPos) || startScreen;
      if (useTailEnd) {
        applyActorPose(eraserState, makeTailContactPose(scr.x, scr.y, 180 + currentAngle, 0.04, scale, eraseTailLen));
      } else {
        applyActorPose(eraserState, { x: scr.x, y: scr.y, angle: currentAngle, z: 0.04, scale });
      }

      if (raw < 1) {
        eraseRafId = requestAnimationFrame(step);
        return;
      }

      eraseRafId = null;
      boardStageElement.classList.remove('is-erasing');
      eraseMaskPathElement.style.strokeDashoffset = '100';

      // Clear old ink/grid cleanly while sheet stays wiped, then land eraser before pencil draws
      activeRules = selectedRules();
      board = Array.from({length: activeRules.boardSize}, () => Array(activeRules.boardSize).fill(0));
      currentPlayer = 1;
      winningLine = null;
      isDrawResult = false;
      drawKey = null;
      rovingCellIndex = 0;
      clearStrikeAnimation();
      boardGridElement?.replaceChildren();
      for (const state of cellStates) {
        clearCellDrawTimer(state);
        if (state.svgElement) {
          state.svgElement.remove();
          state.svgElement = null;
        }
        state.srMark.textContent = '';
        state.value = 0;
        delete state.button.dataset.nextMark;
        state.button.className = 'cell';
        state.button.setAttribute('aria-disabled', 'true');
      }
      playPanelElement?.classList.remove('is-win');
      renderDrawState(false);

      const finishEraseAndDrawGrid = () => {
        if (token !== boardTransitionId) return;
        scheduleHandoff(useTailEnd && eraseTool === preset.tools.grid ? 45 : 110, () => {
          resetArchetypeDecks();
          const onGridDone = () => {
            if (token !== boardTransitionId) return;
            busy = false;
            finished = false;
            onReady();
          };
          if (renderedBoardSize !== activeRules.boardSize || cellStates.length !== activeRules.boardSize * activeRules.boardSize) {
            rebuildBoardGrid(activeRules.boardSize, true, onGridDone);
          } else {
            renderHandDrawnGrid(activeRules.boardSize, true, onGridDone);
          }
        });
      };

      if (useTailEnd && eraseTool === preset.tools.grid && eraserState.pose) {
        const liftPose = { ...eraserState.pose, z: 0.52 };
        animatePoseTween(eraserState, eraserState.pose, liftPose, 95, 0.14, ok2 => {
          if (!ok2 || token !== boardTransitionId) return;
          finishEraseAndDrawGrid();
        });
      } else {
        returnToolToRest(eraseTool, 180, finishEraseAndDrawGrid);
      }
    };

    eraseRafId = requestAnimationFrame(step);
  });
}

function newHumanGame(animateErase = false) {
  stopReplay();
  const setup = () => {
    humanPlayer = Math.random() < 0.5 ? 1 : -1;
    setStatus(humanPlayer === 1 ? 'youStart' : 'aiStarts');
    render(false, false, false, false);
    if (humanPlayer === -1) scheduleAiMove(280);
  };
  if (animateErase) {
    startNewGameWithErase(setup);
  } else {
    cancelBoardTransition();
    resetBoard(false, false);
    setup();
  }
}

function newLocalGame(animateErase = false) {
  stopReplay();
  const setup = () => {
    humanPlayer = 1;
    setStatus('playerTurn', {player: 'X'});
    render(false, false, false, false);
  };
  if (animateErase) {
    startNewGameWithErase(setup);
  } else {
    cancelBoardTransition();
    resetBoard(false, false);
    setup();
  }
}

/* ---------------- AI vs AI Local Simulation & Replay ---------------- */

function seededRng(seed) {
  let a = (seed >>> 0) || 1;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let tVal = Math.imul(a ^ (a >>> 15), 1 | a);
    tVal = (tVal + Math.imul(tVal ^ (tVal >>> 7), 61 | tVal)) ^ tVal;
    return ((tVal ^ (tVal >>> 14)) >>> 0) / 4294967296;
  };
}

function updateScoreboard(summary) {
  $('#x-wins').textContent = summary.x_wins;
  $('#o-wins').textContent = summary.o_wins;
  $('#draws').textContent = summary.draws;
}

function updateSeriesMeta(data, count = data.games.length) {
  $('#series-meta').textContent = t('seriesMeta', {
    seed: data.seed,
    count,
    games: t(count === 1 ? 'gameCountOne' : 'gameCountMany'),
    size: data.board_size,
    win: data.win_length,
  });
}

function scoreThroughReplay() {
  if (!replay) return;
  const completed = replay.game + Number(replay.move >= replay.data.games[replay.game].moves.length);
  const summary = {x_wins: 0, o_wins: 0, draws: 0};
  for (const game of replay.data.games.slice(0, completed)) {
    if (game.winner === 1) summary.x_wins++;
    else if (game.winner === -1) summary.o_wins++;
    else summary.draws++;
  }
  updateScoreboard(summary);
}

function runAiSeries() {
  cancelBoardTransition();
  stopReplay();
  resetBoard(false, false);
  const count = Number($('#series-count').value);
  const rawSeed = $('#seed').value.trim();
  const seed = rawSeed && Number.isSafeInteger(Number(rawSeed)) ? Number(rawSeed) : Math.floor(Math.random() * 100000);
  const rng = seededRng(seed);
  const xAlgo = $('#x-agent').value;
  const oAlgo = $('#o-agent').value;
  const rules = activeRules;

  const games = [];
  const summary = {x_wins: 0, o_wins: 0, draws: 0};
  for (let g = 1; g <= count; g++) {
    const pos = Array.from({length: rules.boardSize}, () => Array(rules.boardSize).fill(0));
    const moves = [];
    let player = 1;
    let res = evaluateBoard(pos, rules);
    while (res.winner === null) {
      const algo = player === 1 ? xAlgo : oAlgo;
      const move = pickAiMove(pos, rules, player, algo, rng);
      if (!move) break;
      pos[move[0]][move[1]] = player;
      moves.push({row: move[0], column: move[1], player});
      player *= -1;
      res = evaluateBoard(pos, rules);
    }
    if (res.winner === 1) summary.x_wins++;
    else if (res.winner === -1) summary.o_wins++;
    else summary.draws++;
    games.push({game: g, winner: res.winner ?? 0, moves, board_size: rules.boardSize, win_length: rules.winLength});
  }

  const data = {seed, x_algorithm: xAlgo, o_algorithm: oAlgo, board_size: rules.boardSize, win_length: rules.winLength, games, summary};
  const last = games[games.length - 1];
  board = Array.from({length: rules.boardSize}, () => Array(rules.boardSize).fill(0));
  for (const m of last.moves) board[m.row][m.column] = m.player;
  winningLine = evaluateBoard(board, rules).line;
  finished = true;

  replay = {data, game: games.length - 1, move: last.moves.length, playing: false};
  updateScoreboard(summary);
  updateSeriesMeta(data);
  $('#scoreboard').classList.remove('hidden');
  $('#replay-controls').classList.remove('hidden');
  $('#pause').textContent = t('replay');
  setStatus('seriesCompleteSummary', {x: summary.x_wins, o: summary.o_wins, draws: summary.draws});
  render(false, true, true);
}

function loadReplayGame() {
  board = Array.from({length: activeRules.boardSize}, () => Array(activeRules.boardSize).fill(0));
  winningLine = null;
  replay.move = 0;
  resetArchetypeDecks();
  renderHandDrawnGrid(activeRules.boardSize);
  setStatus('gameProgress', {current: replay.game + 1, total: replay.data.games.length});
  scoreThroughReplay();
  render(false);
}

function advanceReplay(schedule = true) {
  if (!replay) return;
  const game = replay.data.games[replay.game];
  if (replay.move < game.moves.length) {
    const move = game.moves[replay.move++];
    board[move.row][move.column] = move.player;
    currentPlayer = move.player * -1;
    if (replay.move === game.moves.length) winningLine = evaluateBoard().line;
    setStatus('moveProgress', {current: replay.game + 1, total: replay.data.games.length, move: replay.move});
    scoreThroughReplay();
    render(Number($('#speed').value) >= 250);
  } else if (replay.game + 1 < replay.data.games.length) {
    replay.game++;
    loadReplayGame();
  } else {
    replay.playing = false;
    $('#pause').textContent = t('replay');
    setStatus('seriesCompleteSummary', {
      x: replay.data.summary.x_wins,
      o: replay.data.summary.o_wins,
      draws: replay.data.summary.draws,
    });
    render(false, false);
    return;
  }
  if (schedule && replay.playing) replayTimer = setTimeout(() => advanceReplay(true), Number($('#speed').value));
}

function stopReplay() {
  if (replayTimer) {
    clearTimeout(replayTimer);
    replayTimer = null;
  }
  replay = null;
  $('#replay-controls').classList.add('hidden');
  $('#scoreboard').classList.add('hidden');
}

/* ---------------- Mode & Demo Helpers ---------------- */

function setMode(next) {
  mode = next;
  document.querySelectorAll('.mode-tabs button').forEach(btn => {
    const active = btn.dataset.mode === mode;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-pressed', String(active));
  });
  const settingsGrid = $('.settings');
  settingsGrid.classList.toggle('is-ai-mode', mode === 'ai');
  settingsGrid.classList.toggle('is-local-mode', mode === 'local');
  playPanelElement?.classList.toggle('is-ai-mode', mode === 'ai');
  playPanelElement?.classList.toggle('is-local-mode', mode === 'local');
  playPanelElement?.classList.toggle('is-human-mode', mode === 'human');
  setSeriesPopoverOpen(false);
  $('#start').textContent = t(mode === 'ai' ? 'runSeries' : 'newGame');
  renderAgentAvailability();

  if (mode === 'human') newHumanGame();
  else if (mode === 'local') newLocalGame();
  else {
    stopReplay();
    resetBoard(false, false);
    busy = false;
    finished = true;
    runAiSeries();
  }
}

function applyInitialDemo() {
  cancelBoardTransition();
  activeRules = {boardSize: 3, winLength: 3};
  $('#board-size').value = '3';
  populateWinLengths(3);
  populateAgentSelectors();
  mode = 'human';
  humanPlayer = -1;
  currentPlayer = -1;
  busy = false;
  finished = false;
  winningLine = null;
  isDrawResult = false;
  drawKey = null;
  board = [
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
  ];
  setStatus('yourTurn', {player: 'O'});
  render(false, false, false, false);
  const token = boardTransitionId;
  renderHandDrawnGrid(3, true, () => {
    if (token !== boardTransitionId) return;
    board = [
      [1, 0, 1],
      [0, -1, 0],
      [0, 0, 0],
    ];
    render(true, false, false, false);
    syncTurnMarkerHover();
  });
}

function triggerMidgameDemo() {
  cancelBoardTransition();
  stopReplay();
  if (mode === 'ai') setMode('local');
  resetBoard(false, true);
  const size = activeRules.boardSize;
  if (size === 3) {
    board = [
      [1, -1, 1],
      [0, -1, 0],
      [-1, 1, 0],
    ];
    currentPlayer = 1;
  } else {
    board[1][1] = 1;
    board[1][2] = -1;
    board[2][2] = 1;
    board[2][1] = -1;
    board[0][2] = 1;
    board[3][1] = -1;
    board[2][3] = 1;
    currentPlayer = -1;
  }
  humanPlayer = currentPlayer;
  finished = false;
  winningLine = null;
  setStatus(mode === 'local' ? 'playerTurn' : 'yourTurn', {player: currentPlayer === 1 ? 'X' : 'O'});
  render(true);
}

function triggerWinDemo() {
  cancelBoardTransition();
  stopReplay();
  if (mode === 'ai') setMode('local');
  resetBoard(false, true);
  const size = activeRules.boardSize;
  const win = activeRules.winLength;
  const pattern = demoWinPattern % 4;
  demoWinPattern++;
  const mid = Math.floor(size / 2);

  if (pattern === 0) {
    for (let i = 0; i < win; i++) {
      board[i][i] = 1;
      if (i < win - 1) board[i === 0 ? 1 : 0][i === 0 ? 0 : i] = -1;
    }
  } else if (pattern === 1) {
    for (let i = 0; i < win; i++) {
      board[0][i] = -1;
      if (i < win - 1) board[1][i] = 1;
    }
  } else if (pattern === 2) {
    for (let i = 0; i < win; i++) {
      board[i][mid] = 1;
      const sideCol = mid === 0 ? 1 : 0;
      if (i < win - 1) board[i][sideCol] = -1;
    }
  } else {
    for (let i = 0; i < win; i++) {
      board[i][win - 1 - i] = -1;
      if (i < win - 1) board[0][i === win - 1 ? 0 : i] = 1;
    }
  }

  const res = evaluateBoard();
  finished = true;
  winningLine = res.line;
  isDrawResult = res.winner === 0;
  humanPlayer = 1;
  if (res.winner === 0) setStatus('draw');
  else if (mode === 'local') setStatus('playerWins', {player: res.winner === 1 ? 'X' : 'O'});
  else setStatus(res.winner === humanPlayer ? 'youWin' : 'aiWins');
  render(false, true, true);
}

function triggerDrawDemo() {
  cancelBoardTransition();
  stopReplay();
  if (mode === 'ai') setMode('local');
  resetBoard(false, true);
  const size = activeRules.boardSize;
  if (size === 3) {
    board = [
      [1, -1, 1],
      [1, -1, -1],
      [-1, 1, 1],
    ];
  } else {
    for (let r = 0; r < size; r++) {
      for (let c = 0; c < size; c++) {
        board[r][c] = (Math.floor(r / 2) + c) % 2 === 0 ? 1 : -1;
      }
    }
  }
  finished = true;
  winningLine = null;
  isDrawResult = true;
  drawKey = null;
  humanPlayer = 1;
  setStatus('draw');
  render(false, true, true);
}

function refreshDynamicContent() {
  if (!board.length) return;
  setStatus(statusState.key, statusState.params);
  $('#start').textContent = t(mode === 'ai' ? 'runSeries' : 'newGame');
  if (replay) {
    const complete = replay.game === replay.data.games.length - 1
      && replay.move >= replay.data.games[replay.game].moves.length;
    $('#pause').textContent = t(complete ? 'replay' : replay.playing ? 'pause' : 'resume');
    updateSeriesMeta(replay.data);
  }
  render(false);
}

/* ---------------- Event Listeners & Boot ---------------- */

document.querySelectorAll('.mode-tabs button').forEach(btn => {
  btn.onclick = () => setMode(btn.dataset.mode);
});

document.querySelectorAll('[data-language]').forEach(btn => {
  btn.onclick = () => {
    language = btn.dataset.language;
    translateStaticContent();
    populateAgentSelectors();
    updatePreferenceControls();
    refreshDynamicContent();
  };
});

$('#theme-toggle').onclick = () => {
  theme = theme === 'dark' ? 'light' : 'dark';
  updatePreferenceControls();
};

$('#board-size').onchange = () => {
  const size = Number($('#board-size').value);
  populateWinLengths(Math.min(size, 5));
  populateAgentSelectors();
  setMode(mode);
};

$('#win-length').onchange = () => {
  updateSettingsSummary();
  setMode(mode);
};

$('#human-agent').onchange = () => {
  if (mode === 'human') newHumanGame();
  else render(false);
};

$('#x-agent').onchange = () => render(false);
$('#o-agent').onchange = () => render(false);
$('#series-count').onchange = () => updateSettingsSummary();
$('#seed').oninput = () => updateSettingsSummary();

$('#settings-toggle').onclick = () => {
  const toggle = $('#settings-toggle');
  const expanded = toggle.getAttribute('aria-expanded') === 'true';
  toggle.setAttribute('aria-expanded', String(!expanded));
};

const toggleSeriesPopover = () => {
  const isOpen = $('#series-extra')?.classList.contains('is-open');
  setSeriesPopoverOpen(!isOpen);
};
$('#series-extra-toggle')?.addEventListener('click', toggleSeriesPopover);
$('#inline-series-toggle')?.addEventListener('click', toggleSeriesPopover);

document.addEventListener('click', event => {
  if (window.innerWidth <= 720) return;
  if ($('#series-extra')?.classList.contains('is-open')) {
    if (!event.target.closest('#series-extra, #series-extra-toggle, #inline-series-toggle')) {
      setSeriesPopoverOpen(false);
    }
  }
});

document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  if (window.innerWidth <= 720) return;
  if ($('#series-extra')?.classList.contains('is-open')) {
    setSeriesPopoverOpen(false);
  }
});

$('#start').onclick = () => {
  if (mode === 'ai') runAiSeries();
  else if (mode === 'local') newLocalGame(true);
  else newHumanGame(true);
};

$('#pause').onclick = () => {
  if (!replay) return;
  const atEnd = replay.game === replay.data.games.length - 1
    && replay.move >= replay.data.games[replay.game].moves.length;
  if (atEnd) {
    replay.game = 0;
    loadReplayGame();
    replay.playing = true;
    $('#pause').textContent = t('pause');
    replayTimer = setTimeout(() => advanceReplay(true), Number($('#speed').value));
  } else if (replay.playing) {
    replay.playing = false;
    clearTimeout(replayTimer);
    $('#pause').textContent = t('resume');
  } else {
    replay.playing = true;
    $('#pause').textContent = t('pause');
    advanceReplay(true);
  }
};

$('#step').onclick = () => {
  if (!replay) return;
  replay.playing = false;
  clearTimeout(replayTimer);
  const atEnd = replay.game === replay.data.games.length - 1
    && replay.move >= replay.data.games[replay.game].moves.length;
  if (atEnd) {
    replay.game = 0;
    loadReplayGame();
  } else {
    advanceReplay(false);
  }
  $('#pause').textContent = t('resume');
};

/* Variant Studio Bar & Viewport Resize Sync */
window.addEventListener('resize', () => {
  layoutScene3d();
  syncToolStageViewBox();
  syncTurnMarkerHover(true);
});

boardElement?.addEventListener('pointerleave', () => {
  if (hoveredCellButton) {
    hoveredCellButton = null;
    const activeMarker = getActiveTurnMarkerName();
    if (activeMarker) followMarkerHoverSmoothly(activeMarker);
  }
});

const studioToggleBtn = $('#studio-toggle');
if (studioToggleBtn) {
  studioToggleBtn.onclick = () => {
    const controls = $('#studio-controls');
    const expanded = studioToggleBtn.getAttribute('aria-expanded') === 'true';
    studioToggleBtn.setAttribute('aria-expanded', String(!expanded));
    controls?.classList.toggle('collapsed', expanded);
    studioToggleBtn.textContent = expanded ? 'Rozwiń warianty' : 'Zwiń warianty';
  };
}

function triggerEraserPreview() {
  if (mode === 'local') newLocalGame(true);
  else if (mode === 'human') newHumanGame(true);
  else startNewGameWithErase(() => render(false));
}

function setEraserDuration(ms, preview = false) {
  const clamped = Math.max(400, Math.min(2000, Math.round(ms)));
  eraserDurationMs = clamped;
  const slider = $('#eraser-duration');
  const output = $('#eraser-duration-value');
  if (slider) slider.value = String(clamped);
  if (output) output.textContent = `${clamped} ms`;
  document.querySelectorAll('[data-erase-preset]').forEach(btn => {
    btn.setAttribute('aria-pressed', String(Number(btn.dataset.erasePreset) === clamped));
  });
  if (preview) triggerEraserPreview();
}

document.querySelectorAll('[data-erase-preset]').forEach(btn => {
  btn.onclick = () => setEraserDuration(Number(btn.dataset.erasePreset), true);
});

const eraserSlider = $('#eraser-duration');
if (eraserSlider) {
  eraserSlider.oninput = () => setEraserDuration(Number(eraserSlider.value), false);
  eraserSlider.onchange = () => setEraserDuration(Number(eraserSlider.value), true);
}

document.querySelectorAll('[data-variant]').forEach(btn => {
  btn.onclick = () => {
    const key = btn.dataset.variant;
    const value = btn.dataset.value;
    document.querySelectorAll(`[data-variant="${key}"]`).forEach(sibling => {
      sibling.setAttribute('aria-pressed', String(sibling === btn));
    });
    if (key === 'winStyle') {
      winStyle = value;
      document.documentElement.dataset.winStyle = value;
      if (winningLine) renderWinningStrike(true, true);
      else {
        demoWinPattern = 0;
        triggerWinDemo();
      }
    } else if (key === 'drawStyle') {
      drawStyle = value;
      document.documentElement.dataset.drawStyle = value;
      if (isDrawResult) renderDrawState(true);
    } else if (key === 'eraserStyle') {
      document.documentElement.dataset.eraserStyle = value;
      triggerEraserPreview();
    } else if (key === 'erasePattern') {
      erasePattern = value;
      document.documentElement.dataset.erasePattern = value;
      triggerEraserPreview();
    } else {
      document.documentElement.dataset[key] = value;
      if (key === 'layout') {
        setSeriesPopoverOpen(false);
      }
    }
  };
});

const demoMidBtn = $('#demo-midgame');
if (demoMidBtn) demoMidBtn.onclick = triggerMidgameDemo;
const demoWinBtn = $('#demo-win');
if (demoWinBtn) demoWinBtn.onclick = triggerWinDemo;
const demoDrawBtn = $('#demo-draw');
if (demoDrawBtn) demoDrawBtn.onclick = triggerDrawDemo;

function buildPresetSpec(prefix, archetypeIdx) {
  if (prefix === 'x') {
    const [d1, d2] = X_ARCHETYPES[archetypeIdx];
    return {
      prefix: 'x',
      transform: 'translate(0 0)',
      grainTransform: 'translate(1.0 -0.8)',
      paths: [
        {cls: 'mark-stroke mark-stroke-1', d: d1, width: '5.3', opacity: '0.93'},
        {cls: 'mark-grain mark-grain-1', d: d1, width: '1.9', opacity: '0.26', grain: true},
        {cls: 'mark-stroke mark-stroke-2', d: d2, width: '5.2', opacity: '0.93'},
        {cls: 'mark-grain mark-grain-2', d: d2, width: '1.9', opacity: '0.26', grain: true},
      ],
    };
  }
  const d = O_ARCHETYPES[archetypeIdx];
  return {
    prefix: 'o',
    transform: 'translate(0 0)',
    grainTransform: 'translate(1.0 -0.8)',
    paths: [
      {cls: 'mark-stroke mark-stroke-1', d, width: '5.3', opacity: '0.93'},
      {cls: 'mark-grain mark-grain-1', d, width: '1.9', opacity: '0.26', grain: true},
    ],
  };
}

function renderGalleryView() {
  const sheet = $('.notebook-sheet');
  const modeTabs = $('.mode-tabs');
  const playLayout = $('.play-layout');
  if (modeTabs) modeTabs.classList.add('hidden');
  if (playLayout) playLayout.classList.add('hidden');
  $('#studio-bar')?.classList.add('hidden');

  const gallery = document.createElement('section');
  gallery.className = 'variant-gallery';
  gallery.setAttribute('aria-label', 'Katalog wariantów X i O');

  const head = document.createElement('div');
  head.className = 'gallery-head';
  const title = document.createElement('h2');
  title.textContent = `Katalog bazowych kształtów: ${X_ARCHETYPES.length} × X i ${O_ARCHETYPES.length} × O (${X_ARCHETYPES.length + O_ARCHETYPES.length} łącznie)`;
  const back = document.createElement('a');
  back.className = 'gallery-back';
  back.href = '/';
  back.textContent = 'Wróć do gry';
  head.append(title, back);
  gallery.appendChild(head);

  const buildSection = (heading, prefix, count) => {
    const sec = document.createElement('div');
    sec.className = 'gallery-section';
    const h3 = document.createElement('h3');
    h3.textContent = heading;
    const grid = document.createElement('div');
    grid.className = 'gallery-grid';
    for (let i = 0; i < count; i++) {
      const tile = document.createElement('div');
      tile.className = `gallery-tile tile-${prefix}`;
      tile.appendChild(buildMarkSvg(buildPresetSpec(prefix, i), false, false));
      const label = document.createElement('span');
      label.className = 'gallery-label';
      label.textContent = `${prefix.toUpperCase()} #${i + 1}`;
      tile.appendChild(label);
      grid.appendChild(tile);
    }
    sec.append(h3, grid);
    return sec;
  };

  gallery.appendChild(buildSection(`Warianty X (${X_ARCHETYPES.length})`, 'x', X_ARCHETYPES.length));
  gallery.appendChild(buildSection(`Warianty O (${O_ARCHETYPES.length})`, 'o', O_ARCHETYPES.length));
  sheet.appendChild(gallery);
}

/* ---------------- Theme Preset Popover (Gear Switcher) ---------------- */

function applyThemePreset(presetId, persist = true) {
  const wasResetting = Boolean(
    boardStageElement?.classList.contains('is-erasing')
    || (gridTransitionActive && finished)
  );
  const wasBusy = busy;
  cancelBoardTransition();
  document.querySelectorAll('.desk-prop.is-lifted, .scene3d-rest-tool.is-lifted').forEach(el => el.classList.remove('is-lifted'));

  const preset = getPresetById(presetId);
  appliedPresetId = preset.id;
  document.documentElement.dataset.preset = preset.id;
  document.documentElement.dataset.deskStyle = preset.deskStyle;
  document.documentElement.dataset.notebookStyle = preset.notebookStyle;
  document.documentElement.dataset.paper = preset.paper;
  document.documentElement.dataset.holes = preset.holes;
  document.documentElement.dataset.erasePattern = preset.erasePattern;
  document.documentElement.dataset.eraserStyle = preset.eraserStyle;
  erasePattern = preset.erasePattern;
  layoutScene3d();

  if (persist) {
    try {
      localStorage.setItem('ttt-desk-preset-v3', preset.id);
    } catch {
      // Ignore storage quota/privacy mode errors
    }
  }

  if (board.length > 0) {
    busy = false;
    if (wasResetting) {
      resetBoard(false, true, false);
      if (mode === 'human') setStatus(humanPlayer === 1 ? 'youStart' : 'aiStarts');
      else if (mode === 'local') setStatus('playerTurn', { player: 'X' });
      else setStatus('ready');
      render(false, false, false, false);
    } else {
      for (const cellState of cellStates) {
        if (cellState.value === 0) {
          assignCellSpecs(cellState, activeRules.boardSize);
          if (cellState.ghostSvg) {
            cellState.ghostSvg.remove();
            cellState.ghostSvg = null;
          }
        }
      }
      renderHandDrawnGrid(activeRules.boardSize, false);
      render(false, false, false, false);
    }

    if (wasBusy && mode === 'human' && !finished && currentPlayer !== humanPlayer) {
      scheduleAiMove(120);
    } else {
      busy = false;
      syncTurnMarkerHover();
    }
  }

  renderPresetPopover();
}

function renderPresetPopover() {
  const popover = $('#preset-popover');
  if (!popover) return;
  const preset = PRESETS[previewPresetIdx] || PRESETS[0];
  const isApplied = preset.id === appliedPresetId;
  const isPl = language === 'pl';

  const titleEl = $('#preset-popover-title');
  const counterEl = $('#preset-counter');
  const frameEl = $('#preset-preview-frame');
  const nameEl = $('#preset-name');
  const descEl = $('#preset-desc');
  const applyEl = $('#preset-apply');
  const gearBtn = $('#settings-gear-btn');
  const prevBtn = $('#preset-prev');
  const nextBtn = $('#preset-next');
  const closeBtn = $('#preset-close');
  const dotsWrap = $('#preset-dots');

  if (titleEl) titleEl.textContent = isPl ? 'Biurko i pisaki' : 'Desk & Markers';
  if (counterEl) counterEl.textContent = `${previewPresetIdx + 1} / ${PRESETS.length}`;
  if (frameEl) {
    frameEl.dataset.previewPreset = preset.id;
    const previewCfg = preset.scene3d;
    const previewUrl = getActiveScene3dStyle(previewCfg)?.preview || previewCfg?.preview || '';
    frameEl.dataset.hasScene3dPreview = previewUrl ? 'true' : 'false';
    const thumbEl = $('#pv-scene3d-thumb');
    if (thumbEl && previewUrl && thumbEl.getAttribute('src') !== previewUrl) {
      thumbEl.setAttribute('src', previewUrl);
    }
  }
  if (nameEl) nameEl.textContent = isPl ? preset.namePl : preset.nameEn;
  if (descEl) descEl.textContent = isPl ? preset.descPl : preset.descEn;
  if (gearBtn) {
    const lbl = isPl ? 'Ustawienia biurka i pisaków' : 'Desk & marker settings';
    gearBtn.setAttribute('aria-label', lbl);
    gearBtn.title = lbl;
  }
  if (prevBtn) prevBtn.setAttribute('aria-label', isPl ? 'Poprzedni zestaw' : 'Previous set');
  if (nextBtn) nextBtn.setAttribute('aria-label', isPl ? 'Następny zestaw' : 'Next set');
  if (closeBtn) closeBtn.setAttribute('aria-label', isPl ? 'Zamknij' : 'Close');
  if (applyEl) {
    applyEl.disabled = isApplied;
    applyEl.textContent = isApplied
      ? (isPl ? 'Aktywny zestaw' : 'Active set')
      : (isPl ? 'Zastosuj zestaw' : 'Apply set');
  }

  if (dotsWrap) {
    dotsWrap.setAttribute('aria-label', isPl ? `Wybór motywu (1–${PRESETS.length})` : `Choose workspace (1–${PRESETS.length})`);
    dotsWrap.querySelectorAll('.preset-dot').forEach((dot, idx) => {
      const item = PRESETS[idx];
      if (!item) return;
      const current = idx === previewPresetIdx;
      const applied = item.id === appliedPresetId;
      dot.classList.toggle('is-current', current);
      dot.classList.toggle('is-applied', applied);
      dot.setAttribute('aria-pressed', String(current));
      dot.setAttribute('aria-label', `${idx + 1}: ${isPl ? item.namePl : item.nameEn}`);
    });
  }
}

function initPresetPopover() {
  let saved = null;
  try {
    saved = localStorage.getItem('ttt-desk-preset-v3');
  } catch {
    saved = null;
  }
  const initial = getPresetById(saved || DEFAULT_PRESET_ID);
  appliedPresetId = initial.id;
  previewPresetIdx = Math.max(0, PRESETS.indexOf(initial));

  const dotsWrap = $('#preset-dots');
  if (dotsWrap) {
    dotsWrap.replaceChildren();
    PRESETS.forEach((item, idx) => {
      const dot = document.createElement('button');
      dot.type = 'button';
      dot.className = 'preset-dot';
      dot.onclick = () => {
        previewPresetIdx = idx;
        renderPresetPopover();
      };
      dotsWrap.appendChild(dot);
    });
  }

  const popover = $('#preset-popover');
  const gearBtn = $('#settings-gear-btn');
  const closeBtn = $('#preset-close');
  const prevBtn = $('#preset-prev');
  const nextBtn = $('#preset-next');
  const applyBtn = $('#preset-apply');

  if (prevBtn) {
    prevBtn.onclick = () => {
      previewPresetIdx = (previewPresetIdx + PRESETS.length - 1) % PRESETS.length;
      renderPresetPopover();
    };
  }
  if (nextBtn) {
    nextBtn.onclick = () => {
      previewPresetIdx = (previewPresetIdx + 1) % PRESETS.length;
      renderPresetPopover();
    };
  }
  if (applyBtn) {
    applyBtn.onclick = () => {
      const chosen = PRESETS[previewPresetIdx];
      if (chosen) applyThemePreset(chosen.id, true);
    };
  }

  if (popover) {
    popover.addEventListener('beforetoggle', event => {
      if (event.newState === 'open') {
        previewPresetIdx = Math.max(0, PRESETS.findIndex(p => p.id === appliedPresetId));
        renderPresetPopover();
      }
    });
    popover.addEventListener('keydown', event => {
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        previewPresetIdx = (previewPresetIdx + PRESETS.length - 1) % PRESETS.length;
        renderPresetPopover();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        previewPresetIdx = (previewPresetIdx + 1) % PRESETS.length;
        renderPresetPopover();
      }
    });

    if (!Object.hasOwn(HTMLElement.prototype, 'popover') && gearBtn) {
      const setOpen = open => {
        if (open) {
          previewPresetIdx = Math.max(0, PRESETS.findIndex(p => p.id === appliedPresetId));
          renderPresetPopover();
        }
        popover.classList.toggle('is-open-fallback', open);
        if (!open && popover.contains(document.activeElement)) {
          gearBtn.focus();
        }
      };
      gearBtn.addEventListener('click', () => setOpen(!popover.classList.contains('is-open-fallback')));
      closeBtn?.addEventListener('click', () => setOpen(false));
      document.addEventListener('click', e => {
        if (popover.classList.contains('is-open-fallback') && !e.target.closest('#preset-popover, #settings-gear-btn')) {
          setOpen(false);
        }
      });
      document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && popover.classList.contains('is-open-fallback')) setOpen(false);
      });
    }
  }

  applyThemePreset(appliedPresetId, false);
}

function initSceneStyleSwitcher() {
  applySceneStyle('gouache', false);
}

// Boot
initToolActors();
populateBoardSizes();
populateWinLengths(3);
initSceneStyleSwitcher();
initPresetPopover();
translateStaticContent();
updatePreferenceControls();
setEraserDuration(1500, false);
if (new URLSearchParams(window.location.search).get('gallery') === '1') {
  renderGalleryView();
} else {
  applyInitialDemo();
}
