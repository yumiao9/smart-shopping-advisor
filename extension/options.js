// 加载已保存的配置
document.addEventListener('DOMContentLoaded', () => {
  chrome.storage.local.get(['apiBase', 'userProfile'], (result) => {
    if (result.apiBase) document.getElementById('apiBase').value = result.apiBase;
    if (result.userProfile) {
      const p = result.userProfile;
      document.getElementById('gender').value = p.gender || 'female';
      document.getElementById('height').value = p.height_cm || '';
      document.getElementById('weight').value = p.weight_kg || '';
      document.getElementById('bust').value = p.bust_cm || '';
      document.getElementById('waist').value = p.waist_cm || '';
      document.getElementById('hip').value = p.hip_cm || '';
      document.getElementById('shoe').value = p.shoe_size || '';
      document.getElementById('ring').value = p.ring_size || '';
      document.getElementById('fit').value = p.fit_preference || 'regular';
      document.getElementById('allergy').checked = p.metal_allergy || false;
    }
  });
});

function saveServer() {
  const val = document.getElementById('apiBase').value.trim();
  chrome.storage.local.set({ apiBase: val }, () => {
    const el = document.getElementById('serverSaved');
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 2000);
  });
}

function saveProfile() {
  const profile = {
    gender: document.getElementById('gender').value,
    height_cm: parseFloat(document.getElementById('height').value) || null,
    weight_kg: parseFloat(document.getElementById('weight').value) || null,
    bust_cm: parseFloat(document.getElementById('bust').value) || null,
    waist_cm: parseFloat(document.getElementById('waist').value) || null,
    hip_cm: parseFloat(document.getElementById('hip').value) || null,
    shoe_size: parseFloat(document.getElementById('shoe').value) || null,
    ring_size: parseInt(document.getElementById('ring').value) || null,
    fit_preference: document.getElementById('fit').value,
    metal_allergy: document.getElementById('allergy').checked,
    avoid_materials: document.getElementById('allergy').checked ? ['合金','镍'] : [],
  };
  chrome.storage.local.set({ userProfile: profile }, () => {
    const el = document.getElementById('profileSaved');
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 2000);
  });
}
