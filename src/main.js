import './ui/styles.css';
import { GatasEmAcaoGame } from './core/game.js';
import { TitleScreenController } from './ui/titleScreen.js';
import { HudController } from './ui/hud.js';
import { TouchAndInputController } from './ui/touchControls.js';

function showFatalError(msg) {
  const d = document.createElement('div');
  d.id = 'err';
  d.innerHTML = '<h2>Ops!</h2><p></p>';
  d.lastChild.textContent = msg;
  document.body.append(d);
}

async function init() {
  const canvas = document.getElementById('c');
  if (!canvas) {
    showFatalError('Elemento canvas não encontrado.');
    return;
  }

  let titleCtrl = null;
  let hudCtrl = null;
  let touchCtrl = null;

  const uiBridge = {
    setLoadingText: (t) => titleCtrl?.setLoadingText(t),
    onReady: (cat, tier) => {
      titleCtrl?.setReady(cat);
      hudCtrl?.updateQualityButton(tier);
    },
    isReady: () => titleCtrl?.isReady() ?? false,
    updateCatTheme: (g) => titleCtrl?.updateCat(g),
    animateTitleName: () => titleCtrl?.animateName(),
    setMode: (m) => hudCtrl?.setMode(m),
    setTotalRoaches: (n) => hudCtrl?.setTotalRoaches(n),
    showBanner: (t) => hudCtrl?.showBanner(t),
    hideBanner: () => hudCtrl?.hideBanner(),
    popCounter: () => hudCtrl?.popCounter(),
    pulseHurtPanel: () => hudCtrl?.pulseHurtPanel(),
    updateMute: (m) => hudCtrl?.updateMute(m),
    updateQualityButton: (tier) => hudCtrl?.updateQualityButton(tier),
    setQualityBusy: (nextTier) => hudCtrl?.setQualityBusy(nextTier),
    updateHud: (state) => hudCtrl?.update(state),
    showGameOver: (data) => hudCtrl?.showGameOver(data),
    isTouchUI: () => touchCtrl?.isTouchUI() ?? false,
    isDraggingCamera: () => touchCtrl?.isDraggingCamera() ?? false,
    resetTouchVisuals: () => touchCtrl?.resetTouchVisuals(),
    getFichaEl: () => titleCtrl?.ficha ?? null
  };

  const game = new GatasEmAcaoGame(canvas, uiBridge);
  touchCtrl = new TouchAndInputController(canvas, game);
  titleCtrl = new TitleScreenController(game, touchCtrl);
  hudCtrl = new HudController(game, touchCtrl);

  try {
    await game.boot();
  } catch (err) {
    console.error('Erro fatal ao iniciar Gatas em Ação:', err);
    showFatalError(err?.message || 'Erro ao carregar o jogo 3D.');
  }
}

init();
