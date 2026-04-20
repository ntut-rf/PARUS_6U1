find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_PARUS_6U1 gnuradio-PARUS_6U1)

FIND_PATH(
    GR_PARUS_6U1_INCLUDE_DIRS
    NAMES gnuradio/PARUS_6U1/api.h
    HINTS $ENV{PARUS_6U1_DIR}/include
        ${PC_PARUS_6U1_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_PARUS_6U1_LIBRARIES
    NAMES gnuradio-PARUS_6U1
    HINTS $ENV{PARUS_6U1_DIR}/lib
        ${PC_PARUS_6U1_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-PARUS_6U1Target.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_PARUS_6U1 DEFAULT_MSG GR_PARUS_6U1_LIBRARIES GR_PARUS_6U1_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_PARUS_6U1_LIBRARIES GR_PARUS_6U1_INCLUDE_DIRS)
