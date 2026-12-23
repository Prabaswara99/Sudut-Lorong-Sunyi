import { continueRender, delayRender, staticFile } from 'remotion';

let loaded = false;

export const loadLocalFonts = (): void => {
  if (loaded || typeof window === 'undefined') return;
  loaded = true;

  const handle = delayRender('Loading Anton & Barlow Condensed fonts');
  const fonts: Array<[string, string, string]> = [
    ['Anton', 'shared/fonts/Anton-Regular.ttf', '400'],
    ['Barlow Condensed', 'shared/fonts/BarlowCondensed-Regular.ttf', '500'],
    ['Barlow Condensed', 'shared/fonts/BarlowCondensed-Medium.ttf', '600'],
    ['Barlow Condensed', 'shared/fonts/BarlowCondensed-SemiBold.ttf', '700'],
    ['Barlow Condensed', 'shared/fonts/BarlowCondensed-Bold.ttf', '800'],
  ];

  Promise.all(
    fonts.map(async ([family, path, weight]) => {
      const face = new FontFace(family, `url("${staticFile(path)}")`, { weight });
      const loadedFace = await face.load();
      document.fonts.add(loadedFace);
    }),
  )
    .then(() => continueRender(handle))
    .catch((err) => {
      console.error('Failed to load local fonts:', err);
      continueRender(handle);
    });
};
