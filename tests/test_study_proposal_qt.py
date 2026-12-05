"""The shipped compact workflow follows the approved picker and inline link sheet."""
from tests.test_study_navigation_qt import run_scene


def test_compact_workspace_has_one_two_line_picker_with_actions_inside_its_list():
    run_scene('''
        second=dict(document,title='Second book',location=dict(source,card_id=13,page=8))
        ui.load_card_resources=lambda *a: dict(documents=[document,second],recordings=[recording])
        mw.resize(900,850)
        ui.show_resources();w=ui._window;drain();click(w,'book');drain();app.processEvents()
        picker=w.resource_picker
        assert picker.toggle_button.height() >= picker.toggle_button.layout().minimumSize().height()
        assert picker.title.isVisible() and picker.title.height() >= picker.title.fontMetrics().height()
        assert w.picker_row.layout().count()==1
        assert picker.title.text()=='Geometry' and '6' in picker.detail.text()
        assert w.more_resources.isHidden() and w.breadcrumb.isHidden()
        assert w.book_title.isHidden() and w.book_position.isHidden()
        assert all(label.isHidden() for label in w.stage_status.values())
        assert '2' in w.stage_buttons['book'].text()
        picker.toggle_button.click();app.processEvents()
        assert picker.panel.isVisible() and picker.link_button.isVisible() and picker.manage_button.isVisible()
        assert len(picker.resource_buttons)==2
        assert all(button.height() >= button.layout().minimumSize().height() for button in picker.resource_buttons)
        assert picker.list_scroll.verticalScrollBar().maximum()==0
        picker.resource_buttons[1].click();drain()
        assert w._selected_document[1]==13 and not picker.panel.isVisible()
        picker.toggle_button.click();app.processEvents()
        QtTest.QTest.keyClick(picker.toggle_button,QtCore.Qt.Key.Key_Escape)
        assert not picker.panel.isVisible() and not w.visit.closed
        w.close()
    ''')


def test_compact_picker_and_other_resources_use_plain_titles_for_anki_html():
    run_scene('''
        linked=dict(document,title='Atlas &amp; Maps')
        ui.load_card_resources=lambda *a: dict(documents=[linked],recordings=[])
        ui.show_resources();w=ui._window;drain();click(w,'book');drain();app.processEvents()
        picker=w.resource_picker
        assert picker.title.text()=='Atlas & Maps'
        assert 'Atlas &amp; Maps' not in picker.currentText()
        assert w.resources.item(0).text().startswith('Atlas & Maps')
        assert 'Atlas &amp; Maps' in picker.title.toolTip()
        picker.toggle_button.click();app.processEvents()
        title=picker.resource_buttons[0].findChild(QtWidgets.QLabel,'study-picker-title')
        assert title.text()=='Atlas & Maps'
        assert 'Atlas &amp; Maps' in picker.resource_buttons[0].toolTip()
        w.close()
    ''')


def test_open_book_without_a_picker_row_escapes_literal_angle_brackets_in_tooltips():
    run_scene('''
        from frontend.study_resource_widgets import tooltip_html
        assert tooltip_html('A <b> & C\\nD')=='<qt>A &lt;b&gt; &amp; C<br>D</qt>'
        ui.load_card_resources=lambda *a: dict(documents=[],recordings=[])
        ui.resolve_document=lambda *a: dict(path='synthetic.pdf',
            title='Physics &lt;b&gt;Review&lt;/b&gt; &amp; Notes',max_page=20)
        ui.show_resources();w=ui._window;drain()
        w.open_document(dict(source));drain();app.processEvents()
        picker=w.resource_picker
        assert picker.title.text()=='Physics <b>Review</b> & Notes'
        assert picker.title.toolTip().startswith('<qt>Physics &lt;b&gt;Review&lt;/b&gt; &amp; Notes')
        assert picker.toggle_button.toolTip().startswith('<qt>Physics &lt;b&gt;Review&lt;/b&gt; &amp; Notes')
        picker.toggle_button.click();app.processEvents()
        assert picker.resource_buttons
        assert picker.resource_buttons[0].toolTip().startswith('<qt>Physics &lt;b&gt;Review&lt;/b&gt; &amp; Notes')
        w.close()
    ''')


def test_each_checked_library_file_exposes_its_own_location_fields():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.load_resource_library=lambda *a: ([dict(kind='pdf',card_id=12,title='Geometry',available=True),
            dict(kind='video',card_id=23,title='Lecture',available=True)],False)
        dialogs.card_summary=lambda *a:'Original question'
        saved=[]
        dialogs.save_card_resource_links=lambda root,p,col,cid,rows,**kw:saved.append((cid,rows)) or [1,2]
        d=dialogs.CardResourceDialog(41);d.show();drain()
        book=d.resource_rows[('pdf',12)];video=d.resource_rows[('video',23)]
        book.check_box.setChecked(True);video.check_box.setChecked(True);app.processEvents()
        assert book.fields.isVisible() and video.fields.isVisible()
        assert book.start.isHidden() and book.end.isHidden() and video.page.isHidden()
        book.page.setValue(6);book.label.setText('Proof')
        video.start.setText('1:20');video.end.setText('1:40')
        assert book.page.parentWidget() is not video.start.parentWidget()
        assert d.import_button.isVisible() and not d.search.isVisible()
        d.save_button.click();drain()
        assert saved[0][0]==41 and len(saved[0][1])==2
        assert saved[0][1][0]['page']==6 and saved[0][1][0]['label']=='Proof'
        assert (saved[0][1][1]['start'],saved[0][1][1]['end'])==(80.,100.)
    ''')


def test_long_resource_names_elide_with_full_titles_accessible_without_widening_the_workspace():
    run_scene('''
        raw='An extensive resource title ' * 20
        ui.load_card_resources=lambda *a:dict(documents=[dict(document,title=raw)],recordings=[])
        mw.resize(640,850)
        ui.show_resources();w=ui._window;drain();click(w,'book');drain();app.processEvents()
        picker=w.resource_picker
        assert picker.title.text()==raw.strip()
        assert picker.title.displayedText().endswith('…')
        assert raw in picker.toggle_button.toolTip()
        picker.toggle_button.click();app.processEvents()
        assert raw in picker.resource_buttons[0].toolTip()
        assert mw.width()==640 and w.width()<=640
        w.close()
    ''')


def test_link_sheet_uses_the_same_workspace_and_cancel_restores_the_live_card():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.load_resource_library=lambda *a:([],False)
        dialogs.card_summary=lambda *a:'Original question'
        parent=web.parentWidget()
        bridge('link');drain();app.processEvents()
        w=ui._window;sheet=w.active_sheet
        assert sheet is not None and sheet.window() is mw and not sheet.isWindow()
        assert w.header_panel.isVisible() and w.body_stack.currentWidget() is sheet
        assert web.parentWidget() is parent and web.isHidden()
        sheet.reject();app.processEvents()
        assert w.active_sheet is None and w.visit.stage=='card' and not w.visit.closed
        assert web.isVisible() and web.isEnabled() and web.toPlainText()=='Original question'
        assert mw.reviewer.card.id==41 and mw.reviewer.state=='question'
        w.close()
    ''')


def test_manager_exposes_unlink_on_each_resource_row_without_a_selection_step():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.load_resource_library=lambda *a:([],False)
        dialogs.card_summary=lambda *a:'Original question'
        entry=dict(document,link_id=9,owner_card_id=41,label='Proof')
        entries=[entry]
        dialogs.load_card_resources=lambda *a:dict(documents=list(entries),recordings=[])
        def unlink(*a):entries.clear();return dict(kind='pdf',record='Synthetic token')
        dialogs.unlink_card_resource=unlink
        d=dialogs.CardResourceDialog(41,manage=True);d.show();drain();app.processEvents()
        assert len(d.managed_rows)==1 and d.managed_rows[0].unlink_button.isVisible()
        title=d.managed_rows[0].title_button
        assert title.height() >= title.layout().minimumSize().height()
        d.managed_rows[0].unlink_button.click();drain()
        assert not d.managed_rows and d.undo_button.isEnabled()
        d.reject()
    ''')


def test_dismissing_the_link_sheet_collapses_the_picker_and_gives_height_back_to_the_reader():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.load_resource_library=lambda *a:([],False)
        dialogs.card_summary=lambda *a:'Original question'
        mw.resize(900,850)
        ui.show_resources();w=ui._window;drain();click(w,'book');drain();app.processEvents()
        w.resource_picker.toggle_button.click();app.processEvents()
        w.link_resources_button.click();drain();app.processEvents()
        w.active_sheet.reject();mw.resize(640,850);app.processEvents()
        assert not w.resource_picker.panel.isVisible()
        assert w.picker_row.height() <= w.picker_row.sizeHint().height()+2
        assert w.context_panel.height() <= w.context_panel.sizeHint().height()+2
        assert w.book_host.height() > w.height()/2
        w.close()
    ''')


def test_compact_video_view_shows_only_the_selected_media_and_retains_the_pdf_for_return():
    run_scene('''
        ui.show_resources();w=ui._window;drain();click(w,'book');drain()
        reader=w.reader
        click(w,'video');drain();app.processEvents()
        assert w.play_host.isVisible() and w.book_host.isHidden()
        assert w.player_title.isHidden() and w.player_segment.isHidden()
        assert w.reader is reader and w.resource_picker.title.text()=='Lecture'
        click(w,'book');app.processEvents()
        assert w.reader is reader and w.book_host.isVisible() and w.play_host.isHidden()
        assert w.player.paused and w.player.pos==12
        w.close()
    ''')


def test_plain_card_title_and_summary_keep_literal_angle_brackets_and_entities():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        ui.load_card_resources=lambda *a: dict(documents=[document],recordings=[],card_title='Choose <draft> &amp; notes')
        ui.show_resources();w=ui._window;drain()
        assert w.context_title.text()=='Choose <draft> &amp; notes'
        assert w.context_title.toolTip()=='<qt>Choose &lt;draft&gt; &amp;amp; notes</qt>'
        w.close()
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.card_summary=lambda *a:'Choose <draft> for editing'
        dialogs.load_resource_library=lambda *a:([],False)
        d=dialogs.CardResourceDialog(41);drain()
        assert d.summary.text()=='Choose <draft> for editing'
        assert d.summary.toolTip()=='<qt>Choose &lt;draft&gt; for editing</qt>'
        d.reject()
    ''')


def test_library_search_matches_decoded_display_titles_and_raw_html_titles():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.card_summary=lambda *a:'Original question'
        dialogs.load_resource_library=lambda *a:([
            dict(kind='pdf',card_id=12,title='Atlas &amp; Maps',available=True),
            dict(kind='pdf',card_id=13,title='[DAMA] Guide {A}{B} libgen.li',available=True)],False)
        d=dialogs.CardResourceDialog(41);drain()
        row_atlas=d.resource_rows[('pdf',12)]
        row_dama=d.resource_rows[('pdf',13)]
        d.search.setText('Atlas & Maps')
        assert not row_atlas.isHidden() and row_dama.isHidden()
        d.search.setText('Atlas &amp; Maps')
        assert not row_atlas.isHidden() and row_dama.isHidden()
        d.search.setText('[DAMA]')
        assert row_atlas.isHidden() and not row_dama.isHidden()
        d.reject()
    ''')


def test_recording_titles_and_labels_respect_html_versus_plain_text_provenance():
    run_scene('''
        rec_with_label=dict(row,available=True,label='Review <draft> clip',recording=dict(title='Atlas &amp; Maps',kind='video'))
        rec_blank_label=dict(row,start=20.,end=30.,available=True,label='',recording=dict(title='Atlas &amp; Maps',kind='video'))
        rec_missing=dict(row,start=40.,end=50.,available=False,label='Review <draft> clip',recording=None)
        ui.load_card_resources=lambda *a: dict(documents=[document],recordings=[rec_with_label,rec_blank_label])
        ui.resolve_recording=lambda *a: dict(title='Atlas &amp; Maps',kind='video')
        ui.show_resources();w=ui._window;drain();click(w,'video');drain();app.processEvents()
        assert w.resources.item(1).text().startswith('Review <draft> clip\\n')
        assert w.resources.item(1).toolTip().startswith('<qt>Review &lt;draft&gt; clip<br>')
        assert w.resources.item(2).text().startswith('Atlas & Maps\\n')
        picker=w.resource_picker
        assert picker.title.text()=='Atlas & Maps'
        assert 'Atlas &amp; Maps' in picker.title.toolTip()
        assert w.player_title.text()=='Atlas & Maps'
        ui.load_card_resources=lambda *a: dict(documents=[],recordings=[rec_missing])
        ui.resolve_link_rows=lambda *a: []
        w.refresh();drain();app.processEvents()
        assert picker.title.text()=='Review <draft> clip'
        assert picker.title.toolTip()=='<qt>Review &lt;draft&gt; clip</qt>'
        assert picker.toggle_button.toolTip().startswith('<qt>Review &lt;draft&gt; clip<br>')
        w.close()
    ''')


def test_preview_accessible_name_and_media_detail_plain_text_format():
    run_scene('''
        from frontend import card_resource_dialog as dialogs
        dialogs.get_active_profile=lambda:profile[0]
        dialogs.card_summary=lambda *a:'Original question'
        dialogs.load_resource_library=lambda *a:([dict(kind='pdf',card_id=12,title='Atlas &amp; Maps',available=True)],False)
        dialogs.resolve_document=lambda *a:dict(path='synthetic.pdf',max_page=8)
        dialogs.file_signature=lambda *a:(1,2)
        image=QtGui.QImage(20,20,QtGui.QImage.Format.Format_RGB32)
        dialogs.render_link_page=lambda *a:dict(image=image,maximum=8)
        d=dialogs.CardResourceDialog(41);drain()
        assert d.preview_panel.media_detail.textFormat()==QtCore.Qt.TextFormat.PlainText
        d.resource_rows[('pdf',12)].check_box.setChecked(True)
        d.preview(('pdf',12));drain()
        accessible=d.preview_panel.page_image.accessibleName()
        assert 'Atlas & Maps' in accessible and '&amp;' not in accessible
        d.reject()
    ''')


def test_recording_link_dialog_and_player_decode_stored_html_titles():
    run_scene('''
        from frontend import recording_link_dialog as link_dialog
        from frontend import recording_player
        class DummyPlayer(QtWidgets.QWidget):
            def __init__(self,parent,**kw):super().__init__(parent);self.ready=True
            def load(self,*a,**kw):pass
            def pause(self):pass
            def dispose(self):pass
        link_dialog.RecordingPlayer=DummyPlayer
        link_dialog.get_active_profile=lambda:profile[0]
        link_dialog.list_recordings=lambda *a:([dict(card_id=23,title='Atlas &amp; Maps',available=True)],False)
        link_dialog.resolve_document=lambda *a:dict(path='synthetic.pdf',title='Book &amp; Notes')
        link_dialog.file_signature=lambda *a:(1,2)
        link_dialog.resolve_recording=lambda *a:dict(card_id=23,kind='video',title='Atlas &amp; Maps',path='synthetic.mp4',signature=(1,2))
        mw.col=types.SimpleNamespace(get_card=lambda cid:None)
        d=link_dialog.RecordingLinkDialog(dict(kind='pdf',card_id=12,page=3))
        drain()
        assert 'Book & Notes' in d.summary.text() and '&amp;' not in d.summary.text()
        assert d.list.item(0).text()=='Atlas & Maps'
        d.search.setText('Atlas & Maps')
        assert d.list.count()==1
        d.choose();drain()
        assert d.label.text()=='Atlas & Maps'
        d.reject()

        class Signal:
            def __init__(self):self._fns=[]
            def connect(self,fn):self._fns.append(fn)
        class FakeMedia:
            def __init__(self,*a):
                self.mediaStatusChanged=Signal()
                self.durationChanged=Signal()
                self.positionChanged=Signal()
                self.playbackStateChanged=Signal()
                self.errorOccurred=Signal()
            def setAudioOutput(self,*a):pass
            def setVideoOutput(self,*a):pass
            def setSource(self,*a):pass
            def setPosition(self,*a):pass
            def setPlaybackRate(self,*a):pass
            def play(self):pass
            def pause(self):pass
            def stop(self):pass
        recording_player.file_signature=lambda p:(1,2)
        player=recording_player.RecordingPlayer(media_factory=FakeMedia)
        if player.media is None:
            raise RuntimeError('QtMultimedia unavailable')
        player.ready=True
        player.recording=dict(path='synthetic.mp4',signature=(1,2),title='Atlas &amp; Maps')
        player._play()
        assert player.status.text()=='Atlas & Maps'
        player.dispose()
    ''')
