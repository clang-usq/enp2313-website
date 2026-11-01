console.log('Loaded system overview.js');

(async () => {
    const { default: mermaid } = await import(
        'https://cdn.jsdelivr.net/npm/mermaid@12/dist/mermaid.esm.min.mjs'
    );

    mermaid.initialize({
        startOnLoad: false,
        fontFamily: 'Arial, sans-serif',
        flowchart: {
            theme: 'neutral',
            look: 'classic',
            nodeSpacing: 40,
            rankSpacing: 30,
            wrappingWidth: 220,
        },
    });
    await mermaid.run({ querySelector: '.mermaid' });
})();
