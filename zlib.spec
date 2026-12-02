# 32-bit libraries are needed by wine.

%define shortname z
%define major 1
%define libname %mklibname %{shortname} %{major}
%define lib32name lib%{shortname}%{major}
%define devname %mklibname %{shortname} -d
%define dev32name lib%{shortname}-devel
%define libminizip %mklibname minizip %{major}
%define devminizip %mklibname minizip -d
%define _disable_lto 1
%bcond_without minizip
# (tpg) enable PGO build
%ifnarch riscv64
%bcond_without pgo
%else
%bcond_with pgo
%endif

Summary:	The zlib compression and decompression library
Name:		zlib
Version:	1.4
Release:	1
Group:		System/Libraries
License:	BSD
Url:		https://www.gzip.org/zlib/
Source0:	http://www.zlib.net/%{name}-%{version}.tar.xz
Source1:	zlib.rpmlintrc
# dropped (no longer applies): Patch2:		zlib-1.2.7-get-rid-of-duplicate-pkgconfig-lib-search-path.patch
# https://github.com/madler/zlib/pull/210
# dropped (no longer applies): Patch6:		zlib-1.2.5-minizip-fixuncrypt.patch
# resolves: RH#844791
# dropped (no longer applies): Patch7:		zlib-1.2.7-z-block-flush.patch
# resolves: #985344
# http://mail.madler.net/pipermail/zlib-devel_madler.net/2013-August/003081.html
# dropped (no longer applies): Patch8:		zlib-1.2.8-minizip-include.patch
# (tpg) does this is still needed ?
#Patch9:		zlib-1.2.8-rsync-Z_INSERT_ONLY.patch
# dropped (no longer applies): Patch11:	zlib-1.3.2-speedup-by-using-memcmp.patch
# The 2018 aarch64 patches replaced inflate.c with a forked copy and
# hooked deflate.c. That fork does not contain the 1.4 inflate fixes, so
# it is not applied. aarch64 builds the same C inflate as the other arches.

BuildRequires:	make
BuildRequires:	util-linux
BuildRequires:	kernel-headers
BuildRequires:	slibtool

%if %{with minizip}
%package -n %{libminizip}
Summary:	Minizip manipulates files from a .zip archive
Group:		System/Libraries

%description -n %{libminizip}
Minizip manipulates files from a .zip archive.

%package -n %{devminizip}
Summary:	Development files for the minizip library
Group:		Development/C
Requires:	%{libminizip} = %{version}-%{release}
Requires:	%{devname} = %{version}-%{release}
Provides:	minizip-devel = %{version}-%{release}

%description -n %{devminizip}
This package contains the libraries and header files needed for
developing applications which use minizip.
%endif

%description
The zlib compression library provides in-memory compression and
decompression functions, including integrity checks of the uncompressed
data.  This version of the library supports only one compression method
(deflation), but other algorithms may be added later, which will have
the same stream interface.  The zlib library is used by many different
system programs.

%package -n %{libname}
Summary:	The zlib compression and decompression library
Group:		System/Libraries
%rename		%{_lib}zlib1
%rename		%{name}
%rename		%{name}1
%rename		%{_lib}z1_

%description -n %{libname}
The zlib compression library provides in-memory compression and
decompression functions, including integrity checks of the uncompressed
data.  This version of the library supports only one compression method
(deflation), but other algorithms may be added later, which will have
the same stream interface.  The zlib library is used by many different
system programs.

%package -n %{devname}
Summary:	Header files and libraries for developing apps which will use zlib
Group:		Development/C
Requires:	%{libname} = %{version}-%{release}
%rename		%{_lib}zlib-devel
%rename		%{name}-devel
%rename		%{name}1-devel

%description -n %{devname}
This package contains the header files and libraries needed to develop programs
that use the zlib compression and decompression library.

%ifarch %{x86_64}
%package -n %{lib32name}
Summary:	The zlib compression and decompression library (32-bit)
Group:		System/Libraries
Conflicts:	zlib1 < 1.2.6-3

%description -n %{lib32name}
This package contains the zlib library.

%package -n %{dev32name}
Summary:	Header files and libraries for developing apps which will use zlib (32-bit)
Group:		Development/C
Requires:	%{lib32name} = %{version}-%{release}
Requires:	%{devname} = %{version}-%{release}

%description -n %{dev32name}
This package contains the header files and libraries needed to develop programs
that use the zlib compression and decompression library.
%endif

%prep
%autosetup -p1

%ifarch %{x86_64}
mkdir build32
cd build32
CC=gcc CXX=g++ CFLAGS="`echo %{optflags} |sed -e 's,-m64,-m32,g'` -m32" ../configure --shared --prefix=%{_prefix}
%endif

%build
%serverbuild_hardened

%ifarch %{x86_64}
cd build32
%make_build
cd ..
%endif

#(peroyvind): be sure to remove -m64/-m32 flags as they're not overridable
RPM_OPT_FLAGS="$(echo $RPM_OPT_FLAGS | sed -e 's/-m.. //g') -O3"

%if %{with pgo}
CFLAGS_PGO="$RPM_OPT_FLAGS -fprofile-instr-generate"
CXXFLAGS_PGO="$RPM_OPT_FLAGS -fprofile-instr-generate"
FFLAGS_PGO="$CFLAGS_PGO"
FCFLAGS_PGO="$CFLAGS_PGO"
LDFLAGS_PGO="%{ldflags} -fprofile-instr-generate"
export LLVM_PROFILE_FILE=%{name}-%p.profile.d
export LD_LIBRARY_PATH="$(pwd)"
CFLAGS="${CFLAGS_PGO}" CXXFLAGS="${CXXFLAGS_PGO}" FFLAGS="${FFLAGS_PGO}" FCFLAGS="${FCFLAGS_PGO}" LDFLAGS="${LDFLAGS_PGO}" CC="%{__cc}" ./configure --static --shared
sed -i 's|CC=gcc|CC=%{__cc}|g' Makefile
sed -i 's|LDSHARED=gcc|LDSHARED=%{__cc}|g' Makefile

make V=1  %{?_smp_mflags}

cat *.c | ./minigzip -6 | ./minigzip -d > /dev/null
cat *.c | ./minigzip -4 | ./minigzip -d > /dev/null
cat *.c | ./minigzip -9 | ./minigzip -d > /dev/null
unset LD_LIBRARY_PATH
unset LLVM_PROFILE_FILE
llvm-profdata merge --output=%{name}.profile *.profile.d
rm -f *.profile.d
make clean
%endif

mkdir objs
cd objs
%if %{with pgo}
    CFLAGS="$RPM_OPT_FLAGS -fprofile-instr-use=$(realpath ../%{name}.profile)" \
    CXXFLAGS="%{optflags} -fprofile-instr-use=$(realpath ../%{name}.profile)" \
    LDFLAGS="%{ldflags} -fprofile-instr-use=$(realpath ../%{name}.profile)" \
    CC="%{__cc}" \
%else
    CFLAGS="$RPM_OPT_FLAGS" LDFLAGS="%{?ldflags}" \
    CC="%{__cc}" \
%endif
    ../configure --shared --prefix=%{_prefix} --libdir=%{_libdir}
    export LDFLAGS="$LDFLAGS -Wl,-z,relro -Wl,-z,now"
    sed -i 's|CC=gcc|CC=%{__cc}|g' Makefile
    sed -i 's|LDSHARED=gcc|LDSHARED=%{__cc}|g' Makefile
    %make_build
    make test
    ln -s ../zlib.3 .
cd -

%if %{with minizip}
cd contrib/minizip
make clean ||:
autoreconf --install
# %{ldflags} carries -pie for executables. On the shared-library link,
# slibtool then produces no libminizip.so.
mz_ldflags=$(printf '%s' "%{?ldflags}" | sed -E 's/(^| )-pie( |$)/ /g; s/(^| )-specs=[^ ]*/ /g')
%if %{with pgo}
    CFLAGS="$RPM_OPT_FLAGS -fprofile-instr-use=$(realpath ../../%{name}.profile)" \
    CXXFLAGS="%{optflags} -fprofile-instr-use=$(realpath ../../%{name}.profile)" \
    LDFLAGS="$mz_ldflags -fprofile-instr-use=$(realpath ../../%{name}.profile)" \
    CC="%{__cc}" \
%else
    CFLAGS="$RPM_OPT_FLAGS" LDFLAGS="$mz_ldflags" \
    CC="%{__cc}" \
%endif
LD_LIBRARY_PATH="$(realpath ../../objs)" LDFLAGS="${LDFLAGS} -L$(realpath ../../objs)" %configure --enable-static=no
# slibtoolize's ltmain.sh is a stub, and configure still writes the GNU
# libtool driver. sh ./libtool then exits 0 without compiling. The makefile
# invokes libtool through the shell, so this has to be a script.
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/slibtool "$@"' > libtool
chmod +x libtool
%make_build
cd -
%endif

%install
install -d %{buildroot}%{_prefix}
install -d %{buildroot}%{_libdir}

%ifarch %{x86_64}
install -d %{buildroot}%{_prefix}/lib
cd build32
%make_install
cd ..
%endif

make install -C objs prefix=%{buildroot}%{_prefix} libdir=%{buildroot}%{_libdir}

install -d %{buildroot}/%{_lib}
mv %{buildroot}%{_libdir}/libz.so.%{major}* %{buildroot}/%{_lib}/
ln -srf %{buildroot}/%{_lib}/libz.so.%{major}.* %{buildroot}%{_libdir}/libz.so

%if %{with minizip}
cd contrib/minizip
%make_install
cd -

rm -fr %{buildroot}%{_libdir}/libminizip.la
# slibtool still installs a static library when --enable-static=no.
rm -f %{buildroot}%{_libdir}/libminizip.a
# https://bugzilla.redhat.com/show_bug.cgi?id=1424609
# https://github.com/madler/zlib/pull/229
rm -fr %{buildroot}%{_includedir}/minizip/crypt.h
%endif

%files -n %{libname}
%doc README
/%{_lib}/libz.so.%{major}*

%files -n %{devname}
%doc README doc/algorithm.txt
%{_mandir}/man3/zlib.3*
%{_libdir}/*.a
%{_libdir}/*.so
%{_libdir}/pkgconfig/zlib.pc
# these needs to be installed, otherwise it won't be possible to link against
# it if building for 32 bit on 64 bit
%{_includedir}/*.h
%if %{with minizip}
%exclude %{_libdir}/libminizip.so
%endif

%if %{with minizip}
%files -n %{libminizip}
%{_libdir}/libminizip.so.%{major}*

%files -n %{devminizip}
%{_libdir}/pkgconfig/minizip.pc
%{_libdir}/libminizip.so
%{_includedir}/minizip
%endif

%ifarch %{x86_64}
%files -n %{lib32name}
%{_prefix}/lib/libz.so.%{major}*

%files -n %{dev32name}
%{_prefix}/lib/libz.so
%{_prefix}/lib/libz.a
%{_prefix}/lib/pkgconfig/zlib.pc
%endif
