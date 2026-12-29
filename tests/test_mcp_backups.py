"""Backups use the native format and preserve the live MCP recovery channel."""

from tests.test_mcp_anki import native


def test_native_compatible_backup_restore_can_itself_be_undone_after_restart(tmp_path):
    native(
        tmp_path,
        """
        import json, sqlite3, tempfile, zipfile
        from unittest.mock import patch
        from backend.restore_bundle import precheck_backup
        from backend.statistics import save_stats
        settings_store={'mcp_enabled':True,'mcp_allow_writes':True}
        def save_settings(value):settings_store.clear();settings_store.update(value)
        def service():return McpService(str(root),'A','context',config=dict(settings_store),alive=lambda:True,save_config=save_settings)
        svc=service()
        note,cid=seed('Original before backup')
        path=root/'full.zip'
        def apply(action,**parameters):
            p=call('preview_operation',action=action,parameters=parameters)
            return call('apply_advanced_plan',plan_id=p['plan_id'])
        workspaces=[]
        temporary_directory=tempfile.TemporaryDirectory
        def track_workspace(*args,**kwargs):
            workspace=temporary_directory(*args,**kwargs)
            if kwargs.get('prefix')=='incremento-mcp-backup-':
                workspaces.append(Path(workspace.name))
            return workspace
        before={'lifetime':{'type':{'items':12},'tags':{},'mode':{}}}
        later={'lifetime':{'type':{'items':99},'tags':{},'mode':{}}}
        save_stats(str(root),'A',before)
        write=zipfile.ZipFile.write
        def update_after_snapshot(archive,source,arcname,*args,**kwargs):
            if arcname=='anki/all_decks.apkg':
                save_stats(str(root),'A',later)
            return write(archive,source,arcname,*args,**kwargs)
        with patch.object(tempfile,'TemporaryDirectory',track_workspace), patch.object(zipfile.ZipFile,'write',update_after_snapshot):
            exported=apply('backup_export',path=str(path))
        with zipfile.ZipFile(path) as exported_file:
            assert json.loads(exported_file.read('user_files/A/custom_learn_stats.json'))==before
            snapshot=root/'copied.db'
            snapshot.write_bytes(exported_file.read('user_files/A/incremento.db'))
        with sqlite3.connect(snapshot) as db_snapshot:
            assert json.loads(db_snapshot.execute("SELECT data FROM stats WHERE scope='lifetime'").fetchone()[0])==before['lifetime']
        assert len(workspaces)==1
        assert workspaces[0].parent==path.parent
        assert not workspaces[0].exists()
        assert precheck_backup(path,target_profile='A').card_count==1
        note['Front']='After backup';col.update_note(note)
        restored=apply('backup_restore',path=str(path))
        assert col.get_note(note.id)['Front']=='Original before backup'
        assert settings_store['mcp_enabled'] and settings_store['mcp_allow_writes']
        restart();call('undo_change',undo_id=restored['undo_id'])
        assert col.get_note(note.id)['Front']=='After backup'
        assert call('get_undo_history')['items']
        call('undo_change',undo_id=exported['undo_id'])
        assert not path.exists()
    """,
    )
