from dash import html, dcc
import dash_bootstrap_components as dbc


# Créer les boutons à partir des positions ++ gérer les deux pages via le fichier texte
def create_button(aiguillage_id, pos):
    """Crée un bouton avec image positionné"""
    return html.Button(
        html.Img(
            id=f'img-{aiguillage_id}',
            src=f'/assets/{pos['droit']}.png',  # Image du bouton
            style={
                'width': f'{pos['w']}px',
                'height': f'{pos['h'] }px',
                'object-fit': 'contain',
                'pointer-events': 'none'
            }
        ),
        id=f'btn-{aiguillage_id}',
        n_clicks=0,
        className='button-aiguillage',
        style={
            'position': 'absolute',
            'left': f'{pos['x']}px',
            'top': f'{pos['y']}px',
            'background': 'transparent',
            'border': 'none',
            'cursor': 'pointer',
            'padding': '0'
        }
    )

STATE_BTN_DROIT = {
    'background-color': '#6c757d', 'color': 'white', 'border': 'none',
    'border-radius': '8px', 'padding': '12px 8px', 'cursor': 'pointer',
    'width': '85px', 'text-align': 'center', 'transition': 'all 0.3s ease',
    'font-family': 'Arial, sans-serif'
}
STATE_BTN_DEVIE = {
    'background-color': '#28a745', 'color': 'white', 'border': 'none',
    'border-radius': '8px', 'padding': '12px 8px', 'cursor': 'pointer',
    'width': '85px', 'text-align': 'center', 'transition': 'all 0.3s ease',
    'font-family': 'Arial, sans-serif',
    'box-shadow': '0 0 10px rgba(40,167,69,0.5)'
}

STATE_HEADER_STYLE = {
    'font-weight': 'bold', 'font-size': '12px', 'text-align': 'center',
    'color': '#495057', 'border-bottom': '2px solid #dee2e6', 'padding-bottom': '4px'
}
STATE_SLOT_LABEL_STYLE = {
    'font-size': '11px', 'color': '#888', 'text-align': 'right',
    'padding-right': '6px', 'align-self': 'center'
}
# Emplacement vide (aucun aiguillage affecté) : même taille qu'un bouton
STATE_EMPTY_SLOT_STYLE = {'width': '85px', 'min-height': '58px', 'margin': '4px'}

# Les 8 sorties d'une puce (une par bit)
STATE_SLOTS = [1 << b for b in range(8)]


def _state_button(aig_id):
    return html.Div(
        html.Button(
            [html.Div(aig_id, style={'font-weight': 'bold', 'font-size': '13px'}),
             html.Div('DROIT', style={'font-size': '10px', 'margin-top': '4px'})],
            id=f'state-btn-{aig_id}',
            n_clicks=0,
            style=STATE_BTN_DROIT
        ),
        style={'margin': '4px'}
    )


def create_state_tab(positions, dashboard_data):
    """Grille : une colonne par puce I2C, une ligne par sortie (bit).
    Les sorties non affectées restent vides ; les doublons sont listés en dessous."""
    # Grouper par (I2C, spec)
    by_slot = {}
    for aig_id, data in dashboard_data.items():
        by_slot.setdefault((data['i2c'], data['spec']), []).append(aig_id)

    i2c_addrs = sorted({i2c for i2c, _ in by_slot})
    # Sorties standard + éventuelles valeurs hors standard présentes dans le mapping
    slots = sorted(set(STATE_SLOTS) | {spec for _, spec in by_slot})

    # Aiguillages sans mapping I2C → colonne "—" à part
    unmapped = [aig_id for aig_id in positions.keys() if aig_id not in dashboard_data]

    cells = [html.Div()]  # coin haut-gauche
    cells += [html.Div(addr, style=STATE_HEADER_STYLE) for addr in i2c_addrs]
    for spec in slots:
        cells.append(html.Div(f'0x{spec:02X}', style=STATE_SLOT_LABEL_STYLE))
        for addr in i2c_addrs:
            aigs = by_slot.get((addr, spec), [])
            if aigs:
                cells.append(html.Div([_state_button(a) for a in aigs]))
            else:
                cells.append(html.Div(style=STATE_EMPTY_SLOT_STYLE))

    grid = html.Div(cells, style={
        'display': 'grid',
        'grid-template-columns': f'auto repeat({len(i2c_addrs)}, 100px)',
        'column-gap': '10px', 'align-items': 'start', 'justify-items': 'center'
    })

    parts = [grid]
    if unmapped:
        parts.append(html.Div(
            [html.Div('—', style={**STATE_HEADER_STYLE, 'color': '#adb5bd'})]
            + [_state_button(a) for a in unmapped],
            style={'display': 'flex', 'flex-direction': 'column',
                   'margin-left': '20px', 'min-width': '100px'}
        ))

    # Doublons : plusieurs aiguillages sur la même sortie
    doublons = [(addr, spec, aigs) for (addr, spec), aigs in sorted(by_slot.items())
                if len(aigs) > 1]
    if doublons:
        dup_text = html.Div(
            [html.Div('Doublons détectés :', style={'font-weight': 'bold'})]
            + [html.Div(f'{addr} / 0x{spec:02X} : {", ".join(aigs)}')
               for addr, spec, aigs in doublons],
            style={'color': '#dc3545', 'font-size': '14px', 'margin-top': '15px'}
        )
    else:
        dup_text = html.Div('Aucun doublon.',
                            style={'color': '#6c757d', 'font-size': '14px', 'margin-top': '15px'})

    return html.Div([
        html.Div(parts, style={'display': 'flex', 'align-items': 'flex-start'}),
        dup_text,
    ], style={'padding': '20px'})


def create_i2c_tabs(dashboard_data):
    """Crée un onglet par puce I2C avec un voyant par aiguillage"""
    # Grouper par adresse I2C, trié par adresse_spec
    by_i2c = {}
    for aig_id, data in dashboard_data.items():
        i2c = data['i2c']
        if i2c not in by_i2c:
            by_i2c[i2c] = []
        by_i2c[i2c].append((aig_id, data['spec']))

    tabs = []
    for i2c_addr in sorted(by_i2c.keys()):
        aigs = sorted(by_i2c[i2c_addr], key=lambda x: x[1])
        leds = []
        for aig_id, spec in aigs:
            leds.append(html.Div([
                html.Div(
                    id=f'led-{aig_id}',
                    style={
                        'width': '30px',
                        'height': '30px',
                        'border-radius': '50%',
                        'background-color': '#dc3545',
                        'margin': '0 auto 6px auto',
                        'box-shadow': '0 0 5px rgba(0,0,0,0.3)',
                        'transition': 'all 0.3s ease'
                    }
                ),
                html.Div(aig_id, style={'font-size': '11px', 'text-align': 'center'}),
                html.Div(f'0x{spec:02X}', style={'font-size': '10px', 'color': '#888', 'text-align': 'center'}),
            ], style={'margin': '8px', 'width': '55px'})
            )
        tabs.append(dbc.Tab(
            label=i2c_addr,
            children=[html.Div(leds, style={'display': 'flex', 'flex-wrap': 'wrap', 'padding': '15px'})]
        ))

    return dbc.Tabs(tabs)



TRIAGE_BTN_STYLE = {
    'width': '70px', 'height': '52px',
    'background-color': '#0d6efd', 'color': 'white',
    'border': 'none', 'border-radius': '6px',
    'font-size': '15px', 'font-weight': 'bold',
    'cursor': 'pointer', 'transition': 'all 0.2s ease',
    'box-shadow': '0 2px 6px rgba(13,110,253,0.4)'
}


def create_triage_row(triage_data):
    """Rangée de boutons T75→T71 pour le tableau de triage, sous la planche."""
    keys_sorted = sorted(triage_data.keys(), reverse=True)  # T75 à gauche
    buttons = [
        html.Button(key, id=f'triage-btn-{key}', n_clicks=0, style=TRIAGE_BTN_STYLE)
        for key in keys_sorted
    ]
    return html.Div(buttons, style={
        'display': 'flex', 'flex-direction': 'row',
        'justify-content': 'center',
        'gap': '10px', 'padding': '10px',
        'margin-top': '10px'
    })


def layout(positions, dashboard_data, triage_data):
    layout = html.Div([
        dcc.Store(id='aiguillages-state', data={aig_id: False for aig_id in positions.keys()}),
        dbc.Tabs([
            dbc.Tab(
                label="Niveau 0",
                tab_id="0",
                children=[html.Div(
                    style={
                        'position': 'relative',
                        'width': '1050px', 'height': '620px',
                        'background-image': 'url("assets/planche haute2025.png")',
                        'background-size': 'contain',
                        'background-repeat': 'no-repeat',
                        'background-position': 'top-left',
                        'margin': 'auto', 'border': '0px'
                    },
                    children=[
                        *[create_button(aig_id, pos)
                          for aig_id, pos in positions.items() if pos["table"] == "h"]
                    ]
                )]
            ),
            dbc.Tab(
                label="Niveau -1",
                tab_id="-1",
                children=[html.Div([
                    # Image planche avec boutons aiguillages
                    html.Div(
                        style={
                            'position': 'relative',
                            'width': '1050px', 'height': '620px',
                            'background-image': 'url("assets/planche basse2026.png")',
                            'background-size': 'contain',
                            'background-repeat': 'no-repeat',
                            'background-position': 'top-left',
                            'flex-shrink': '0'
                        },
                        children=[
                            *[create_button(aig_id, pos)
                              for aig_id, pos in positions.items() if pos["table"] == "b"]
                        ]
                    ),
                    # Rangée boutons triage (sous la planche)
                    create_triage_row(triage_data),
                ], style={
                    'display': 'flex',
                    'flex-direction': 'column',
                    'align-items': 'center'
                })]
            ),
            dbc.Tab(
                label="États",
                tab_id="states",
                children=[create_state_tab(positions, dashboard_data)]
            ),
        ]),
        html.Div([
            dcc.ConfirmDialogProvider(
                html.Button('Redémarrer le programme', className='btn btn-outline-danger btn-sm'),
                id='restart-confirm',
                message="Redémarrer le programme ?\n\nLes fichiers de config seront relus "
                        "et tous les aiguillages remis en position droite.",
            ),
            html.Div(id='restart-info', style={'margin-top': '6px', 'font-size': '14px'}),
            dcc.Store(id='restart-dummy'),
        ], style={'margin-top': '20px', 'text-align': 'center'}),
    ])

    return layout