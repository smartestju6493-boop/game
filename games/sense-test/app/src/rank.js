// Firebase 랭킹: 익명 로그인(기기마다 uid 하나) + Firestore sense-test_scores/{uid}
// 실시간 구독 없음. 버튼을 눌렀을 때만 종목별 1~3위를 한 번 읽고, 최고 기록을 깼을 때만 한 번 씁니다.
import { initializeApp } from 'firebase/app';
import { initializeAuth, indexedDBLocalPersistence, browserLocalPersistence, signInAnonymously, onAuthStateChanged } from 'firebase/auth';
import { getFirestore, collection, doc, setDoc, query, orderBy, limit, getDocsFromServer } from 'firebase/firestore';
import { firebaseConfig } from './config.js';

const TOP = 3;
const COLLECTION = 'sense-test_scores'; // 게임마다 컬렉션을 따로 쓴다 (docs/adding-a-game.md)
const timeout = (p, ms) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms))]);

export function createRank() {
  if (!firebaseConfig) {
    const off = async () => { throw new Error('off'); };
    return { enabled: false, uid: () => null, top: off, upload: off };
  }
  const app = initializeApp(firebaseConfig);
  const auth = initializeAuth(app, { persistence: [indexedDBLocalPersistence, browserLocalPersistence] });
  const db = getFirestore(app);
  const col = collection(db, COLLECTION);

  let uid = null;
  const authed = new Promise(resolve => onAuthStateChanged(auth, u => { if (u) { uid = u.uid; resolve(u); } }));
  signInAnonymously(auth).catch(() => {});

  // 한 종목의 1~3위 (문서 읽기 최대 3건)
  async function top(m) {
    const snap = await timeout(getDocsFromServer(query(col, orderBy('b_' + m, 'desc'), limit(TOP))), 10000);
    return snap.docs.map(d => ({ ...d.data(), id: d.id }));
  }

  // 이 폰의 기록 전체를 내 자리에 덮어쓰기 (쓰기 1건, 읽기 0건)
  async function upload(record) {
    const user = await timeout(authed, 8000);
    await timeout(setDoc(doc(db, COLLECTION, user.uid), record), 10000);
  }

  return { enabled: true, uid: () => uid, top, upload };
}
