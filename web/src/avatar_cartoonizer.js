/**
 * 圣诞节庆盛装默认角色控制器与手绘节日徽章渲染器 (avatar_cartoonizer.js v27.0)
 */
export function renderFestiveHeroBadge(outCanvas) {
  if (!outCanvas) return;
  const S = 128;
  outCanvas.width = S;
  outCanvas.height = S;
  const ctx = outCanvas.getContext('2d');

  // 极光深海夜空圆底
  const bg = ctx.createRadialGradient(S * 0.5, S * 0.42, 8, S * 0.5, S * 0.5, S * 0.52);
  bg.addColorStop(0.0, '#183d5d');
  bg.addColorStop(0.55, '#0c203e');
  bg.addColorStop(1.0, '#071226');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, S, S);

  // 星点与极光柔带
  const aur = ctx.createLinearGradient(0, 14, S, 64);
  aur.addColorStop(0, 'rgba(94, 245, 223, 0.28)');
  aur.addColorStop(0.5, 'rgba(130, 112, 255, 0.24)');
  aur.addColorStop(1, 'rgba(255, 214, 120, 0.22)');
  ctx.fillStyle = aur;
  ctx.beginPath();
  ctx.ellipse(S * 0.5, 36, 56, 22, -0.18, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = 'rgba(255, 248, 225, 0.85)';
  for (const [sx, sy, sr] of [
    [22, 28, 1.6],
    [104, 24, 1.8],
    [98, 48, 1.3],
    [20, 56, 1.2],
  ]) {
    ctx.beginPath();
    ctx.arc(sx, sy, sr, 0, Math.PI * 2);
    ctx.fill();
  }

  // 圣诞红雪花毛衣肩胸
  ctx.fillStyle = '#c81d2e';
  ctx.beginPath();
  ctx.ellipse(S * 0.5, 118, 44, 28, 0, Math.PI, Math.PI * 2);
  ctx.fill();

  // 松林绿白针织围巾与金色小铜铃
  ctx.fillStyle = '#16653c';
  ctx.beginPath();
  ctx.roundRect(38, 86, 52, 16, 8);
  ctx.fill();
  ctx.strokeStyle = '#fbf5ea';
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(41, 94);
  ctx.lineTo(87, 94);
  ctx.stroke();

  ctx.fillStyle = '#f7cf65';
  ctx.beginPath();
  ctx.arc(64, 99, 4.2, 0, Math.PI * 2);
  ctx.fill();

  // 温暖卡通少年脸庞与微红脸颊
  ctx.fillStyle = '#f6cab0';
  ctx.beginPath();
  ctx.arc(64, 66, 23, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = 'rgba(244, 118, 118, 0.34)';
  ctx.beginPath();
  ctx.arc(49, 71, 4.6, 0, Math.PI * 2);
  ctx.arc(79, 71, 4.6, 0, Math.PI * 2);
  ctx.fill();

  // 灵动暖棕双眼与微笑
  ctx.fillStyle = '#2d1a12';
  ctx.beginPath();
  ctx.arc(55, 65, 2.8, 0, Math.PI * 2);
  ctx.arc(73, 65, 2.8, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(54.2, 64, 1.0, 0, Math.PI * 2);
  ctx.arc(72.2, 64, 1.0, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = '#9e4b3b';
  ctx.lineWidth = 2.0;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.arc(64, 71, 5.5, 0.18 * Math.PI, 0.82 * Math.PI);
  ctx.stroke();

  // 蓬松栗棕碎盖刘海
  ctx.fillStyle = '#3c2519';
  ctx.beginPath();
  ctx.moveTo(40, 61);
  ctx.quadraticCurveTo(44, 43, 64, 43);
  ctx.quadraticCurveTo(84, 43, 88, 61);
  ctx.quadraticCurveTo(79, 53, 72, 57);
  ctx.quadraticCurveTo(64, 51, 56, 57);
  ctx.quadraticCurveTo(48, 53, 40, 61);
  ctx.fill();

  // 圣诞红帽身 + 奶油白毛绒帽檐 + 毛球
  ctx.fillStyle = '#d8182e';
  ctx.beginPath();
  ctx.moveTo(40, 45);
  ctx.quadraticCurveTo(62, 12, 95, 34);
  ctx.quadraticCurveTo(82, 41, 87, 47);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = '#fbf8f3';
  ctx.beginPath();
  ctx.roundRect(38, 41, 52, 11, 5.5);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(96, 36, 7.2, 0, Math.PI * 2);
  ctx.fill();
}

export class PhotoCartoonAvatarController {
  constructor(playerGroup) {
    this.playerGroup = playerGroup;
    this.hero = null;
    this.currentProfile = {
      hairHex: '#3c2519',
      skinHex: '#f6cab0',
      topHex: '#c81d2e',
      irisHex: '#2b1810',
      hairFluff: 1.0,
      showAntlers: false,
      showSantaHat: true,
      showScarf: true,
    };
  }

  bindHero(hero, badgeCanvas = null) {
    this.hero = hero;
    this.applyProfile(this.currentProfile);
    if (badgeCanvas) {
      renderFestiveHeroBadge(badgeCanvas);
    }
  }

  applyProfile(partialProfile = {}) {
    Object.assign(this.currentProfile, partialProfile);
    if (this.hero) this.hero.applyProfile(this.currentProfile);
  }
}
