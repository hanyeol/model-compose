# music-performance

Render a notated score (MusicXML / MIDI) into an expressive MIDI performance — adding timing, dynamics, pedal, and composer-specific style that a flat score lacks.

### VirtuosoNet

Dasaem Jeong et al.'s hierarchical RNN (ISMIR / TISMIR) that predicts per-note expressive parameters (tempo deviation, velocity, articulation, pedal) conditioned on a chosen composer style. Pick this when you have a MusicXML piano score and want an interpretable, composer-conditioned rendering without training your own model.

- **Checkpoints**: `dasaem/virtuosonet` (`checkpoint_best.pt` + `han_measnote_gru.yml`)
- **Format / Driver**: `pt` / `custom` (`virtuoso-net`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cpu: <1GB` / `cuda: <1GB`
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-performance
    driver: custom
    family: virtuoso-net
    model:
      repository: dasaem/virtuosonet
      allow_patterns:
        - checkpoint_best.pt
        - han_measnote_gru.yml
    device: auto
    max_concurrent_count: 1
    action:
      score: ${input.score as file}
      composer: ${input.composer as select/Bach,Balakirev,Beethoven,Brahms,Chopin,Debussy,Glinka,Haydn,Liszt,Mozart,Prokofiev,Rachmaninoff,Ravel,Schubert,Schumann,Scriabin | Chopin}
      params:
        bool_pedal: ${input.bool_pedal as boolean | false}
        disklavier: ${input.disklavier as boolean | false}
  ```
