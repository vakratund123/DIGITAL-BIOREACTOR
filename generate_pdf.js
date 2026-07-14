const puppeteer = require('puppeteer');
const path = require('path');

(async () => {
  console.log('Launching browser...');
  const browser = await puppeteer.launch();
  const page = await browser.newPage();
  
  // Adjust viewport for a better layout scaling in PDF
  await page.setViewport({ width: 1200, height: 800 });

  const filePath = `file://${path.resolve('public/ai7-pilot-proposal.html')}`;
  console.log(`Loading file: ${filePath}`);
  
  await page.goto(filePath, { waitUntil: 'networkidle0' });
  
  // Wait for Chart.js animations to finish and elements to fade in
  console.log('Waiting for charts to render...');
  await new Promise(r => setTimeout(r, 3000));
  
  const outputPath = 'public/ai7-pilot-proposal.pdf';
  console.log(`Saving PDF to: ${outputPath}`);
  
  await page.pdf({
    path: outputPath,
    format: 'A4',
    printBackground: true,
    margin: { top: '20px', right: '20px', bottom: '20px', left: '20px' }
  });
  
  await browser.close();
  console.log('PDF successfully generated!');
})();
