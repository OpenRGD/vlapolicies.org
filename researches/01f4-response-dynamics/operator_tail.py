# Final component of the portable source. Run the output of pack.py.
def inspect_episode(home):
    info={}
    try:
        tree=Tree(home)
        states,actions=episode(tree,info)
        if not info["timestamps"]["exact_f32_grid"]:
            raise Skip("different_timestamp_grid")
        values=compare_episode(states,actions)
        verify_again(home,tree)
        return dict(receipt(), status="compared", checks=info,
                    sources_stable_on_reread=True, **values)
    except Skip as exc:
        reason=exc.args[0]
    except (ValueError,TypeError,ArithmeticError,RuntimeError,KeyError,OSError):
        reason="reader_or_numeric_error"
    except Exception:
        reason="unsupported_environment_or_data"
    return dict(receipt(),status="withheld",reason=reason,review=info.get("review",[]))


if __name__ == "__main__":
    if not (sys.platform.startswith("linux") and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and sys.version_info>=(3,9) and len(sys.argv)==1):
        raise SystemExit("Linux, Python 3.9+. python -I -B -S SO101-01F4.py")
    report=inspect_episode(Path.home())
    print(json.dumps(report, separators=(",",":"), allow_nan=False))
    if report["status"]!="compared":
        raise SystemExit(2)
